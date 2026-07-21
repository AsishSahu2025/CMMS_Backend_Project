# Documents Module

## Overview

The **Documents** module is a reusable document management system for the CMMS Backend. It enables uploading and managing documents for multiple entities such as **Products**, **Components**, **BOMs**, **Manufacturers**, and future modules using Django's **Generic Foreign Key (ContentTypes Framework)**.

Instead of maintaining separate document tables for every module, this module provides a centralized and scalable solution for document storage and management.

---

# Features

- Centralized Document Management
- Upload documents to multiple CMMS modules
- Generic Foreign Key implementation
- CRUD APIs
- JWT Authentication
- Search
- Filtering
- Ordering
- File Size Validation (10 MB)
- Multi-company support
- Django Admin integration
- Automatic deletion of uploaded files when a document is deleted

---

# Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- Django ContentTypes Framework (GenericForeignKey)

---

# Database Model

## Document

| Field | Type | Description |
|--------|------|-------------|
| id | AutoField | Primary Key |
| company | ForeignKey | Company that owns the document |
| content_type | ForeignKey | Django ContentType of the related model |
| object_id | PositiveBigIntegerField | ID of the related object |
| content_object | GenericForeignKey | Generic relationship |
| document_name | CharField | Name of the document |
| file | FileField | Uploaded file |
| uploaded_at | DateTime | Upload timestamp |
| updated_at | DateTime | Last update timestamp |

---

# Generic Foreign Key

The module uses Django's **GenericForeignKey** to associate a document with any model.

```
content_type
object_id
content_object
```

### Example

| Module | Content Type | Object ID |
|----------|--------------|-----------|
| Product | Product | 10 |
| Component | Component | 5 |
| BOM | BOM | 3 |
| Manufacturer | Manufacturer | 2 |

---

# Supported Modules

The Documents module can be integrated with any CMMS module, including:

- Product
- Component
- BOM
- Manufacturer
- Supplier
- Asset
- Machine
- Any future module

---

# API Endpoints

## Create Document

```
POST /documents/create/
```

### Request Type

```
multipart/form-data
```

### Request Fields

| Field | Required |
|--------|----------|
| content_type | Yes |
| object_id | Yes |
| document_name | Yes |
| file | Yes |

---

## List Documents

```
GET /documents/list/
```

### Supports

- Search
- Filtering
- Ordering

---

## Retrieve Document

```
GET /documents/<id>/
```

---

## Update Document

```
PUT /documents/update/<id>/
```

---

## Delete Document

```
DELETE /documents/delete/<id>/
```

---

# Search

Search is supported on:

- document_name

### Example

```
GET /documents/list/?search=datasheet
```

---

# Filtering

Supported filters:

- content_type
- object_id

### Example

```
GET /documents/list/?content_type=15&object_id=5
```

---

# Ordering

Supported ordering fields:

- document_name
- uploaded_at

### Examples

Ascending

```
GET /documents/list/?ordering=document_name
```

Descending

```
GET /documents/list/?ordering=-uploaded_at
```

---

# Validation

## Duplicate Validation

The serializer prevents duplicate document names for the same object.

Duplicate validation is performed using:

- Company
- Content Type
- Object ID
- Document Name

---

## File Validation

Maximum allowed file size:

```
10 MB
```

If the uploaded file exceeds the limit, the API returns:

```
File size cannot exceed 10 MB.
```

---

# Authentication

All APIs require JWT Authentication.

```
Authorization: Bearer <access_token>
```

---

# Sample Request

```
POST /documents/create/
```

### Form Data

```
content_type = 15
object_id = 5
document_name = Power Supply Datasheet
file = datasheet.pdf
```

---

# Sample Response

```json
{
    "id": 1,
    "company": 1,
    "content_type": 15,
    "object_id": 5,
    "document_name": "Power Supply Datasheet",
    "file": "/media/documents/datasheet.pdf",
    "uploaded_at": "2026-07-21T10:15:20Z",
    "updated_at": "2026-07-21T10:15:20Z"
}
```

---

# Serializer Validation

The serializer validates:

- Duplicate document names
- Company ownership
- Maximum file size
- Generic object association

---

# File Management

The Documents module automatically manages uploaded files.

### On Update

- When a new file is uploaded for an existing document, the previous file is automatically deleted.

### On Delete

- When a document record is deleted, the corresponding physical file is also removed from the storage directory.

This prevents unused files from accumulating in the media folder.

---

# Folder Structure

```
documents/
│
├── migrations/
├── __init__.py
├── admin.py
├── apps.py
├── models.py
├── serializers.py
├── urls.py
├── views.py
└── tests.py
```

---

# Advantages

- Centralized document repository
- Reusable across all CMMS modules
- No duplicate document models
- Generic Foreign Key support
- Scalable architecture
- Reduced code duplication
- Easy maintenance
- Secure company-level document isolation
- Supports unlimited CMMS entities

---

# Future Enhancements

- Document versioning
- Soft delete
- Download API
- File preview
- Audit logs
- Access permissions
- Bulk upload
- Cloud Storage (AWS S3, Azure Blob, MinIO)
- Document approval workflow
- Digital signatures

---

# Developed By

**Rashmi Ranjan Pradhan**  
**Backend Developer**