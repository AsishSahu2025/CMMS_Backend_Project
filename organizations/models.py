from django.db import models

class Organization(models.Model):

    name = models.CharField(max_length=255,unique=True,db_index=True)
    code = models.CharField(max_length=50,unique=True,db_index=True)
    address = models.TextField()
    contact_person = models.CharField(max_length=255,blank=True,null=True)
    contact_number = models.CharField(max_length=20,blank=True,null=True)
    email = models.EmailField(blank=True,null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "organizations"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return self.name
    
class Plant(models.Model):
    organization = models.ForeignKey(Organization,on_delete=models.CASCADE,related_name="plants")
    name = models.CharField(max_length=255,db_index=True)
    code = models.CharField(max_length=50,unique=True,db_index=True)
    address = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "plants"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["organization", "is_active"]),
        ]

    def __str__(self):
        return self.name
    
class Section(models.Model):
    plant = models.ForeignKey(Plant,on_delete=models.CASCADE,related_name="sections")
    name = models.CharField(max_length=255,db_index=True)
    code = models.CharField(max_length=50,db_index=True)
    description = models.TextField(blank=True,null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sections"
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["plant", "code"],
                name="unique_section_code_per_plant"
            )
        ]

        indexes = [
            models.Index(fields=["plant"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["plant", "is_active"]),
            models.Index(fields=["plant", "code"]),
        ]
    
    def __str__(self):
        return self.name
    
class Location(models.Model):
    section = models.ForeignKey(Section,on_delete=models.CASCADE,related_name="locations")
    name = models.CharField(max_length=255,db_index=True)
    code = models.CharField(max_length=50,db_index=True)
    description = models.TextField(blank=True,null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "locations"
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                fields=["section", "code"],
                name="unique_location_code_per_section"
            )
        ]

        indexes = [
            models.Index(fields=["section"]),
            models.Index(fields=["name"]),
            models.Index(fields=["code"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["section", "is_active"]),
            models.Index(fields=["section", "code"]),
        ]

    def __str__(self):
        return self.name
    
