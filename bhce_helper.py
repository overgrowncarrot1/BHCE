#!/usr/bin/env python3
import os
import json
import time
import requests
import argparse
from tqdm import tqdm

class BHCEHelper:
    def __init__(self, username, password, base_url="http://127.0.0.1:8080"):
        self.username = username
        self.password = password
        self.base_url = base_url.rstrip("/")
        self.token = None

    def login(self):
        """Authenticate and store JWT token"""
        url = f"{self.base_url}/api/v2/login"
        payload = {"login_method": "secret", "username": self.username, "secret": self.password}
        r = requests.post(url, json=payload)
        r.raise_for_status()
        self.token = r.json()["data"]["session_token"]
        print("[+] JWT acquired for API requests")

    def _auth_headers(self):
        if not self.token:
            self.login()
        return {"Authorization": f"Bearer {self.token}"}

    def ingest_file(self, filepath):
        """Upload a zip/json file to BloodHound CE with progress bar"""
        headers = self._auth_headers()
    
        # Start file upload job
        print("[*] Starting file upload job...")
        start_url = f"{self.base_url}/api/v2/file-upload/start"
        r = requests.post(start_url, headers=headers, data={})
        r.raise_for_status()
        job_data = r.json()["data"]
        job_id = job_data["id"]
    
        # Use username as email if needed
        if not job_data.get("user_email_address"):
            job_data["user_email_address"] = self.username
    
        print(f"[+] File upload job started: {job_id}")
    
        # Upload the file in chunks with tqdm
        print(f"[*] Uploading file {filepath} to job {job_id}...")
        upload_url = f"{self.base_url}/api/v2/file-upload/{job_id}"
        file_headers = headers.copy()
        file_headers["Content-Type"] = "application/zip"
        file_headers["X-File-Upload-Name"] = os.path.basename(filepath)
    
        file_size = os.path.getsize(filepath)
        chunk_size = 1024 * 1024  # 1 MB per chunk
    
        with open(filepath, "rb") as f, tqdm(total=file_size, unit="B", unit_scale=True, desc="Uploading") as pbar:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                r = requests.post(upload_url, headers=file_headers, data=chunk)
                if r.status_code >= 400:
                    raise Exception(f"Upload failed: {r.status_code} {r.text}")
                pbar.update(len(chunk))
                time.sleep(0.05)  # small delay to avoid flooding the server
    
        print(f"[+] File uploaded successfully to job {job_id}")
    
        # End the file upload job
        print(f"[*] Ending file upload job {job_id}...")
        end_url = f"{self.base_url}/api/v2/file-upload/{job_id}/end"
        r = requests.post(end_url, headers=headers)
        r.raise_for_status()
        print(f"[+] File upload job {job_id} ended successfully")
        print("[+] Ingestion complete, may need to refresh bloodhound page")

    def clear_database(self):
        """Clear all collected data"""
        url = f"{self.base_url}/api/v2/clear-database"
        payload = {
            "deleteCollectedGraphData": True,
            "deleteFileIngestHistory": True,
            "deleteDataQualityHistory": True,
            "deleteAssetGroupSelectors": [0]
        }
        headers = self._auth_headers()
        headers["Content-Type"] = "application/json"
        headers["Prefer"] = "0"
        headers["accept"] = "text/plain"
        r = requests.post(url, json=payload, headers=headers)
        if r.status_code not in (200, 204):
            raise Exception(f"Clear database failed: {r.status_code} {r.text}")
        print("[+] Database cleared successfully, may need to refresh bloodhound page")

    def upload_queries(self, queries_file):
        """Upload custom queries from JSON"""
        with open(queries_file, "r") as f:
            queries = json.load(f)
        url = f"{self.base_url}/api/v2/saved-queries"
        headers = self._auth_headers()
        headers["Content-Type"] = "application/json"

        failed = []
        for count, query in enumerate(queries, start=1):
            r = requests.post(url, headers=headers, json=query)
            if r.status_code in (200, 201):
                print(f"[+] {count}. Uploaded query: {query.get('name', 'Unnamed query')}")
            else:
                print(f"[-] {count}. Failed to upload {query.get('name', 'Unnamed query')} ({r.status_code})")
                failed.append(query.get("name", "Unnamed query"))
            time.sleep(1 / 55)  # throttle

        if failed:
            print(f"[-] Failed queries: {failed}")
        else:
            print("[+] All queries uploaded successfully")

    def delete_queries(self, queries_file):
        """Delete queries defined in the JSON file"""
        with open(queries_file, "r") as f:
            queries = json.load(f)

        url = f"{self.base_url}/api/v2/saved-queries"
        r = requests.get(url, headers=self._auth_headers())
        if r.status_code != 200:
            raise Exception(f"Failed to list saved queries: {r.status_code} {r.text}")

        existing = r.json()["data"]
        deleted = 0
        skipped = 0
        print("[*] Deleting queries...")
        for q in tqdm(queries, desc="Deleting queries", unit="query"):
            qname = q.get("name")
            if not qname:
                continue
            match = next((item for item in existing if item["name"] == qname), None)
            if match:
                qid = match["id"]
                d = requests.delete(f"{self.base_url}/api/v2/saved-queries/{qid}", headers=self._auth_headers())
                if d.status_code == 204:
                    deleted += 1
                else:
                    print(f"[-] Failed to delete query {qname}: {d.status_code} {d.text}")
            else:
                skipped += 1
            time.sleep(1 / 55)

        print(f"\n[+] Done! Deleted {deleted}, skipped {skipped}")


def main():
    parser = argparse.ArgumentParser(description="BloodHound CE helper (API only)")
    parser.add_argument("-u", "--username", required=True)
    parser.add_argument("-p", "--password", required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8080", help="BloodHound CE base URL (default: http://127.0.0.1:8080)")
    parser.add_argument("--ingest", help="File to ingest (zip/json)")
    parser.add_argument("--clear", action="store_true", help="Clear the database")
    parser.add_argument("--upload-queries", help="Upload queries JSON file")
    parser.add_argument("--delete-queries", help="Delete queries defined in the given JSON file")

    args = parser.parse_args()

    # Pass the user-selected URL (or default)
    helper = BHCEHelper(args.username, args.password, base_url=args.url)

    if args.ingest:
        helper.ingest_file(args.ingest)
    if args.clear:
        helper.clear_database()
    if args.upload_queries:
        helper.upload_queries(args.upload_queries)
    if args.delete_queries:
        helper.delete_queries(args.delete_queries)

if __name__ == "__main__":
    main()
