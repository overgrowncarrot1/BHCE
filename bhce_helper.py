#!/usr/bin/env python3
import os
import subprocess
import argparse
import requests
import sys
import json
from tqdm import tqdm
import threading, time

BHCLI_REPO = "https://github.com/exploide/bloodhound-cli.git"
BHCLI_FOLDER = "bloodhound-cli"

class BHCEHelper:
    def __init__(self, username, password, base_url="http://127.0.0.1:8080"):
        self.username = username
        self.password = password
        self.base_url = base_url
        self.token = None
        self.bhcli_path = os.path.join(BHCLI_FOLDER, "venv", "bin", "bhcli")
        self.bootstrap_bhcli()

    def bootstrap_bhcli(self):
        # Clone repo if missing
        if not os.path.exists(BHCLI_FOLDER):
            print(f"[+] Cloning bhcli from {BHCLI_REPO}")
            subprocess.run(["git", "clone", BHCLI_REPO], check=True)
        # Create venv if missing
        venv_path = os.path.join(BHCLI_FOLDER, "venv")
        if not os.path.exists(venv_path):
            print("[+] Creating virtual environment")
            subprocess.run(["python3", "-m", "venv", venv_path], check=True)
        # Install bhcli if binary missing
        if not os.path.exists(self.bhcli_path):
            print("[+] Installing bhcli in venv")
            subprocess.run([os.path.join(venv_path, "bin", "pip"), "install", "."], cwd=BHCLI_FOLDER, check=True)

    # Authenticate bhcli to get API key
    def bhcli_auth(self):
        cmd = [self.bhcli_path, "auth", "-u", self.username, "-p", self.password, self.base_url]
        print(f"[+] Running bhcli auth...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr)
            raise Exception("bhcli auth failed")
        print("[+] bhcli authenticated successfully")

    # Upload (ingest) a file via bhcli
    def ingest_file(self, filepath):
        self.bhcli_auth()  # ensure bhcli API key
    
        cmd = [self.bhcli_path, "upload", filepath]
        print(f"[+] Uploading file {filepath} (auto-ingest)...")
    
        # Spinner/progress bar while bhcli runs
        done = False
    
        def spinner():
            with tqdm(total=0, bar_format="Uploading... {bar} {elapsed}") as pbar:
                while not done:
                    time.sleep(0.1)
                    pbar.update(0)  # just refresh
    
        t = threading.Thread(target=spinner)
        t.start()
    
        result = subprocess.run(cmd, capture_output=True, text=True)
        done = True
        t.join()
    
        if result.returncode != 0:
            print(result.stderr)
            raise Exception("File upload/ingest failed")
    
        print(f"[+] File uploaded and ingested: {filepath}")

    # Login to get JWT for API calls like clear/upload queries
    def login(self):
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

    # Clear the database
    def clear_database(self):
        if not self.token:
            self.login()  # Get JWT for BloodHound API
    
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
    
        print("[+] Database cleared successfully")


    def upload_queries(self, queries_file):
        if not self.token:
            self.login()  # get JWT
    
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
            time.sleep(1 / 55)  # avoid rate-limit
    
        if failed:
            print(f"[-] Failed queries: {failed}")
        else:
            print("[+] All queries uploaded successfully")

    def delete_queries(self, queries_file):
        """
        Delete queries from BloodHound CE by matching names from a JSON file.
        """
        if not self.token:
            self.login()
    
        with open(queries_file, "r") as f:
            queries = json.load(f)
    
        url = f"{self.base_url}/api/v2/saved-queries"
        r = requests.get(url, headers={"Authorization": f"Bearer {self.token}"})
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
                del_url = f"{self.base_url}/api/v2/saved-queries/{qid}"
                d = requests.delete(del_url, headers={"Authorization": f"Bearer {self.token}"})
                if d.status_code == 204:
                    deleted += 1
                else:
                    print(f"[-] Failed to delete query {qname}: {d.status_code} {d.text}")
            else:
                skipped += 1
    
            time.sleep(1 / 55)  # throttle to match upload rate-limit
    
        print(f"\n[+] Done! Deleted {deleted}, skipped {skipped}")

    def download_queries(self, url=None, save_path="Queries.json"):
        """
        Download the BloodHound CE custom queries JSON file.
        
        Args:
            url (str): URL to download from. Defaults to SpecterOps GitHub.
            save_path (str): Path to save the downloaded file.
        """
        if url is None:
            url = "https://raw.githubusercontent.com/SpecterOps/BloodHoundQueryLibrary/refs/heads/main/Queries.json"
        
        print(f"[+] Downloading custom queries from {url} ...")
        r = requests.get(url)
        if r.status_code == 200:
            with open(save_path, "w") as f:
                f.write(r.text)
            print(f"[+] Queries downloaded and saved to {save_path}")
        else:
            raise Exception(f"Failed to download queries: HTTP {r.status_code}")


DEFAULT_QUERIES_URL = "https://raw.githubusercontent.com/SpecterOps/BloodHoundQueryLibrary/refs/heads/main/Queries.json"

def main():
    parser = argparse.ArgumentParser(description="BloodHound CE helper")
    parser.add_argument("-u", "--username", required=True)
    parser.add_argument("-p", "--password", required=True)
    parser.add_argument("--ingest", help="File to ingest (zip/json)")
    parser.add_argument("--clear", action="store_true", help="Clear the database")
    parser.add_argument("--upload-queries", help="Upload queries JSON file")
    parser.add_argument("--delete-queries", help="Delete queries defined in the given JSON file.")
    parser.add_argument(
        "--download-queries",
        nargs="?",
        const="https://raw.githubusercontent.com/SpecterOps/BloodHoundQueryLibrary/refs/heads/main/Queries.json",
        help="Download the latest BloodHound CE custom queries JSON. Defaults to SpecterOps GitHub raw JSON. Optionally provide a different URL."
    )
    
    args = parser.parse_args()
    helper = BHCEHelper(args.username, args.password)
    
    # Only download if the user actually passed --download-queries
    if args.download_queries:
        helper.download_queries(url=args.download_queries)
        return  # exit after download
    
    # Authenticate only if other operations are requested
    if args.ingest or args.upload_queries or args.delete_queries or args.clear:
        helper.bhcli_auth()
    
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
