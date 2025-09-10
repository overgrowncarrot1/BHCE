# **BHCEHelper**

**BHCEHelper** is a Python helper tool for **BloodHound CE**, simplifying tasks like uploading and deleting custom queries, ingesting files, and clearing the database.

---

## **Table of Contents**

1. [Features](#features)  
2. [How to Run](#how-to-run)  
3. [Arguments](#arguments)  
4. [Examples](#examples)

---

## **Features**

- Upload and ingest `.zip` or `.json` files via **bhcli**  
- Clear the BloodHound CE database  
- Upload custom queries from a JSON file  
- Delete custom queries by name from a JSON file  
- Download the latest custom queries JSON from [SpecterOps BloodHoundQueryLibrary](https://github.com/SpecterOps/BloodHoundQueryLibrary)

---

## **How to run** 

```python3 bhce_helper.py -u <username> -p <password> [OPTIONS]```

## **Arguments**

Arguments
Option	Description
--ingest <file>	Upload and ingest a file (.zip or .json) via bhcli.
--clear	Clear the BloodHound CE database.
--upload-queries <file>	Upload a JSON file containing custom queries.
--delete-queries <file>	Delete queries defined in a JSON file (matches by query name).
--download-queries [url]	Download the latest BloodHound CE custom queries JSON. Defaults to SpecterOps GitHub. Optionally provide a custom URL.