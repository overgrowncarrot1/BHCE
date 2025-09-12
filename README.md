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

Ensure Bloodhound is started, if help is needed starting BloodhoundCE https://wiki.nwrt.io/index.php/BloodhoundCE

```python3 bhce_helper.py -u <username> -p <password> [OPTIONS]```

## **Arguments**

| Argument | Description |
|----------|-------------|
| `--ingest` | Upload and ingest a file (.zip or .json) via bhcli. |
| `--clear` | Clear the BloodHound CE database. |
| `--upload-queries` | Upload a JSON file containing custom queries. |
| `--delete-queries` | Delete queries defined in a JSON file (matches by query name). |
| `--download-queries [url]` | Download the latest BloodHound CE custom queries JSON. Defaults to SpecterOps GitHub. Optionally provide a custom URL. |

## **Examples**

### **Bloodhound-Python**

```bloodhound-python -u samwell.tarly@north.sevenkingdoms.local -p Heartsbane -d essos.local -ns 192.168.56.11 -c All --zip```

![alt text](Images/image.png)

### ***Ingest Data**

```python3 bhce_helper.py -u admin -p '1qaz2wsx!QAZ@WSX' --ingest 20250911235129_bloodhound.zip```

![alt text](Images/image1.png)

Going to BloodhoundCE we can see the data was ingested

![alt text](Images/image2.png)

### **Upload-Queries**

```python3 bhce_helper.py -u admin -p '1qaz2wsx!QAZ@WSX' --upload-queries Queries.json```

![alt text](Images/image3.png)

![alt text](Images/image4.png)

### **Clear Database**

```python3 bhce_helper.py -u admin -p '1qaz2wsx!QAZ@WSX' --clear```

![alt text](Images/image5.png)

Going back to explore

![alt text](Images/image6.png)

### **Delete-Queries**

```python3 bhce_helper.py -u admin -p '1qaz2wsx!QAZ@WSX' --delete-queries Queries.json```

![alt text](Images/image7.png)