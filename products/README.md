# CMMS Backend Project
## Overview: 
   This app is designed to manage the product and its  product categories for multicompanies where each company can access and manage only its own products and product categories while preventing access to data belonging to other companies.
   
  
#  Features
## Company Authentication

- The application implements JWT(JSON Web Token) based authentication to ensure secure access for each company.The authentication process consist of two steps
  
### Company Registration:
  A new company is registered by providing the required details such as company name,email,password and phone no.After successful registration,the company account is created and the password is securely hashed before being stored.

### Company Login:
 After registration,the company can log in using its registered email and password.Upon successful authentication,the system generates a JWT access token and refresh token

### Access Protected API:
- Includes the access token in the request header
 Authorization: Bearer `<access_token>`

### Company-Level data isolation
- Every authenticated request identifies the  logged-in company.
- A company cannot view,update or delete another company's record.

# Technology used
 - Python 3.11.1
 - Django 5.2.15
 - DjangoRESTFramework 3.17.1
 - PostgreSQL
 - PyJWT
 - DjangoRESTframework SimpleJWT 5.5.1
  
# Database models

## ProductCategory:
- Stores Product Category information    for each registered company.
- Ensures each company can manage only its own categories
## Fields:
|Field|Type|Description |
|---|---|--- |
|company  |ForeignKey  | company |
|category_name|CharField | name |
|description |TextField |  description|
|is_active|BooleanField | active_status|
|created_at|DateTime Field | created |
|updated_at |DateTime Field | updated |

## Product
- Stores detailed information about  products belonging to a specific company.
- Ensures company level data isolations.
- Associate every products with its respective company.
  
## Fields

|Field |Type |Description |
|---|--- |--- |
|company |ForeignKey |  |
|Product_category |ForeignKey | |
|Product_uid |CharField | |
|Product_serial_num |CharField | |
|Product_version |CharField| |
|bom_version |CharField | |
|lifecycle_stage |CharField | |
|current_trl |CharField | |
|target_trl |CharField | |
|project_name |CharField | |
|lead_engineer |CharField| |
|design_owner |CharField | |
|start_date |DateField | |
|target_date |DateField | |
|model_number|CharField|
|part_number|CharField|
|firmware_version|CharField|
|hardware_version|CharField|
|processor|CharField|
|status |CharField | |
|product_status |CharField | |
|memory |CharField | |
|storage |CharField| |
|power_supply |CharField | | 
|connectivity |CharField | |
|created_at |DateTimeField | |
|updated_at |DateTimeField | |
 

## Sequence Generator
- Generates unique sequential identifier for different entities in the application.
### Ex: product_uid
```
- PROD-2026-00000004
- PROD-2026-00000003
- PROD-2026-00000002
- PROD-2026-00000001
 ``` 
## Fields

|Field |Type |Description |
|---|---|--- |
|company|ForeignKey | company  |
|entity_name  |CharField  | entity   |
|next_sequence |PositiveBigInteger| positive  |
|created_at  |DateTime |created |
|updated_at  |DateTime |Updated |


# Product Type
- Electronics
- Mechanical

## Database Relationships

```mermaid
erDiagram
    COMPANY ||--o{ PRODUCTCATEGORY : has
    COMPANY ||--o{ PRODUCT : has
    PRODUCTCATEGORY ||--o{ PRODUCT : contains
```
# API Endpoints

## Product Categories
|Method| EndPoint |Description |
| ---    | ---    | ---      |           
| post   |`product/add_product_category/`  | Create a new product_category |
| Get    |`product/list_product_categories/`   | retrieve all active product catagories|
| Patch  |`product/update_product_category/<id>`/ | update an existing product catagories|
| Delete | `/product/delete_product_category/<id>/`| Delete the specific product |


## Product 
|   Method   |  EndPoint |  Description |
| ---  | ---  | ---                     |
| Post |`product/add_product/ `  | create a new product |
| Get  |`product/all_products/ ` | retrieve all products|
| Get  |`product/product_detail/<product_uid>/`  | retrieve a specific product |
| Patch| `product/update_product_category/<id>/` |  update the existing produc |
| Delete| `product/delete_product_category/<id>/`| Delete the specific product | 


## Searchfields
### Product category
  | search_fields  |Description |
  |---|---|
  |`category_name` | search by the category name  |
### Product
|search_fields |Description |
|--- |--- |
|`product_uid`| search the product using the unique_id|
|`product_name`| search the product by name |
|`product_category` | search the product by the associated product category name  |

# Filtering
## Product Category

The Product Category List API supports filtering using the following fields:

| Field | Description |
|-------|-------------|
| `is_active` | Filter product categories by True or false. |

- `GET /product/product_category_list/?is_active=true`

## Product

| Field | Description |
|-------|-------------|
| `company`   | Filter products by company. |
| `is_active` | Filter products by True or  False. |
|  `id`       |  filter products by id  |

-`GET /product/product_list/?company=1`

# Model validation

## Product Category
| Validation | Description  |
|---   |---  |
| `catagory_name`    |  required   |
| `company `   | must reference to the existing company    |
| `category_name`|must be unique within the same company   |
| `Description`  | Optional field        |
| `is_active`    |  Accepts only 'True' or 'false' |

CMMS_Backend_Project
## Product
|validation | Description  |
| ---          |  ----     |
|`product_name`|  Required |    
|`company`     |  Required,Must reference to an existing company |
|`product_category`| Required ,` Must reference to an existing product category '  |
|`product_uid`| 'Must be unique' |
| `is_active` |  Accepts only 'True' or 'False'          |

## Database Constraints

### Product Category

- **Unique Constraint:** `company + category_name`
- Prevents duplicate product category names within the same company.
- Allows different companies to use the same product category name.
  


# Django Admin Features

--  Built-in administrative interfaces

--  Browser based management console

--  Supports CRUD operations

--  Centralized management of users,groups, and permissions

--  customizable and extensible to meet project requirements.

# Future Enhancements

- Implement soft delete functionality
  
- Implement Role-Based Access Control(RBAC)  
  with different permission levels

- Enahance the sequence generator
  
- Introduce Audit-logs 
  
- Add compherensive unit test


# Author 

Soudamini Samal