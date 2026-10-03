from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import Product, ProductComponent, ProductRawMaterial
from components.models import Component
from raw_materials.models import (
    RawMaterial,
    RawMaterialWarehouseStock,
)

from .models import ProductRawMaterialBOM
from .serializers import ProductRawMaterialBOMSerializer


class ProductBOMCreateView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        product_id = request.data.get("product")
        component_id = request.data.get("component")
        component_quantity = request.data.get("component_quantity")

        raw_material_id = request.data.get("raw_material")
        raw_material_quantity = request.data.get("raw_material_quantity")

        bom_name = request.data.get("bom_name")
        part_number = request.data.get("part_number")
        manufacturer = request.data.get("manufacturer")
        supplier = request.data.get("supplier")
        lead_time = request.data.get("lead_time")
        remarks = request.data.get("remarks")
        is_active = request.data.get("is_active", True)

        # Product validation

        if not product_id:
            return Response(
                {
                    "success": False,
                    "message": "Product is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Component validation

        if not component_id:
            return Response(
                {
                    "success": False,
                    "message": "Component is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if component_quantity in [None, ""]:
            return Response(
                {
                    "success": False,
                    "message": "Component quantity is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Raw material validation

        if not raw_material_id:
            return Response(
                {
                    "success": False,
                    "message": "Raw material is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if raw_material_quantity in [None, ""]:
            return Response(
                {
                    "success": False,
                    "message": "Raw material quantity is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # BOM name validation

        if not bom_name:
            return Response(
                {
                    "success": False,
                    "message": "BOM name is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Quantity validation

        try:
            component_quantity = Decimal(str(component_quantity))

            raw_material_quantity = Decimal(str(raw_material_quantity))

        except (InvalidOperation, ValueError, TypeError):

            return Response(
                {
                    "success": False,
                    "message": "Quantity must be a valid number.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if component_quantity <= 0:
            return Response(
                {
                    "success": False,
                    "message": ("Component quantity must be greater than zero."),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if raw_material_quantity <= 0:
            return Response(
                {
                    "success": False,
                    "message": ("Raw material quantity must be greater than zero."),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get product

        product = get_object_or_404(
            Product,
            id=product_id,
            company=request.user,
            is_active=True,
        )

        # Get component

        component = get_object_or_404(
            Component,
            id=component_id,
            company=request.user,
            is_active=True,
        )

        # Get raw material

        raw_material = get_object_or_404(
            RawMaterial,
            id=raw_material_id,
            company=request.user,
            is_active=True,
        )

        # Component unit

        component_unit = component.unit_of_measure

        # Create or update ProductComponent

        product_component, component_created = ProductComponent.objects.get_or_create(
            product=product,
            component=component,
            defaults={
                "quantity": component_quantity,
                "unit": component_unit,
                "is_active": True,
            },
        )

        if not component_created:

            product_component.quantity = component_quantity
            product_component.unit = component_unit
            product_component.is_active = True

            product_component.save(
                update_fields=[
                    "quantity",
                    "unit",
                    "is_active",
                    "updated_at",
                ]
            )

        # Create or update ProductRawMaterial

        product_raw_material, raw_material_created = (
            ProductRawMaterial.objects.get_or_create(
                product_component=product_component,
                raw_material=raw_material,
                defaults={
                    "quantity": raw_material_quantity,
                    "is_active": True,
                },
            )
        )

        if not raw_material_created:

            product_raw_material.quantity = raw_material_quantity
            product_raw_material.is_active = True

            product_raw_material.save(
                update_fields=[
                    "quantity",
                    "is_active",
                    "updated_at",
                ]
            )

        # Get raw material stock

        raw_material_stock = (
            RawMaterialWarehouseStock.objects.filter(
                raw_material=raw_material,
                is_active=True,
            )
            .order_by("-id")
            .first()
        )

        if not raw_material_stock:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Stock information not found for " "the selected raw material."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get unit cost

        unit_price = raw_material_stock.unit_cost

        if unit_price is None:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Unit price not found for the selected " "raw material."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        unit_price = Decimal(str(unit_price))

        if unit_price < 0:
            return Response(
                {
                    "success": False,
                    "message": ("Raw material unit cost cannot be negative."),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Calculate total price

        total_price = raw_material_quantity * unit_price

        # Create BOM

        bom = ProductRawMaterialBOM.objects.create(
            product=product,
            component=component,
            raw_material=raw_material,
            bom_name=bom_name,
            part_number=part_number,
            manufacturer=manufacturer,
            unit_cost=unit_price,
            supplier=supplier,
            lead_time=lead_time,
            remarks=remarks,
            is_active=is_active,
        )

        serializer = ProductRawMaterialBOMSerializer(
            bom,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": (
                    "Product, component, raw material " "and BOM saved successfully."
                ),
                "data": {
                    "product_component_id": product_component.id,
                    "product_raw_material_id": product_raw_material.id,
                    "bom_id": bom.id,
                    "component_unit": component_unit,
                    "raw_material_unit": raw_material.unit,
                    "component_quantity": component_quantity,
                    "raw_material_quantity": raw_material_quantity,
                    "unit_price": unit_price,
                    "total_price": total_price,
                    "bom": serializer.data,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    # ---------------------------------------------------------
    # GET BOM LIST
    # ---------------------------------------------------------

    def get(self, request):

        boms = (
            ProductRawMaterialBOM.objects.filter(product__company=request.user)
            .select_related(
                "product",
                "component",
                "raw_material",
            )
            .order_by("-created_at")
        )

        product_id = request.query_params.get("product")
        component_id = request.query_params.get("component")
        raw_material_id = request.query_params.get("raw_material")
        is_active = request.query_params.get("is_active")
        search = request.query_params.get("search")

        if product_id:
            boms = boms.filter(product_id=product_id)

        if component_id:
            boms = boms.filter(component_id=component_id)

        if raw_material_id:
            boms = boms.filter(raw_material_id=raw_material_id)

        if is_active is not None:
            boms = boms.filter(is_active=is_active.lower() == "true")

        if search:
            boms = boms.filter(
                Q(bom_name__icontains=search)
                | Q(part_number__icontains=search)
                | Q(manufacturer__icontains=search)
                | Q(supplier__icontains=search)
            )

        serializer = ProductRawMaterialBOMSerializer(
            boms,
            many=True,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "BOMs retrieved successfully.",
                "count": boms.count(),
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class ProductBOMDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):

        return get_object_or_404(
            ProductRawMaterialBOM.objects.select_related(
                "product",
                "component",
                "raw_material",
            ),
            id=pk,
            product__company=request.user,
        )

    # ---------------------------------------------------------
    # GET SINGLE BOM
    # ---------------------------------------------------------

    def get(self, request, pk):

        bom = self.get_object(
            request,
            pk,
        )

        product_component = ProductComponent.objects.filter(
            product=bom.product,
            component=bom.component,
        ).first()

        product_raw_material = None

        if product_component:

            product_raw_material = ProductRawMaterial.objects.filter(
                product_component=product_component,
                raw_material=bom.raw_material,
            ).first()

        serializer = ProductRawMaterialBOMSerializer(
            bom,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "BOM retrieved successfully.",
                "data": {
                    "bom": serializer.data,
                    "component_quantity": (
                        product_component.quantity if product_component else None
                    ),
                    "component_unit": (
                        product_component.unit
                        if product_component
                        else bom.component.unit_of_measure
                    ),
                    "raw_material_quantity": (
                        product_raw_material.quantity if product_raw_material else None
                    ),
                    "raw_material_unit": bom.raw_material.unit,
                    "unit_price": bom.unit_cost,
                },
            },
            status=status.HTTP_200_OK,
        )

    # ---------------------------------------------------------
    # PATCH BOM
    # ---------------------------------------------------------

    @transaction.atomic
    def patch(self, request, pk):

        bom = self.get_object(
            request,
            pk,
        )

        component_quantity = request.data.get("component_quantity")

        raw_material_quantity = request.data.get("raw_material_quantity")

        # Get ProductComponent

        product_component = (
            ProductComponent.objects.select_for_update()
            .filter(
                product=bom.product,
                component=bom.component,
            )
            .first()
        )

        if not product_component:

            return Response(
                {
                    "success": False,
                    "message": ("Product component record " "not found."),
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # Get ProductRawMaterial

        product_raw_material = (
            ProductRawMaterial.objects.select_for_update()
            .filter(
                product_component=product_component,
                raw_material=bom.raw_material,
            )
            .first()
        )

        if not product_raw_material:

            return Response(
                {
                    "success": False,
                    "message": ("Product raw material record " "not found."),
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # -------------------------------------------------
        # COMPONENT QUANTITY
        # -------------------------------------------------

        if component_quantity is not None:

            try:
                new_component_quantity = Decimal(str(component_quantity))

            except (InvalidOperation, ValueError, TypeError):

                return Response(
                    {
                        "success": False,
                        "message": ("Component quantity must be " "a valid number."),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if new_component_quantity <= 0:

                return Response(
                    {
                        "success": False,
                        "message": ("Component quantity must be " "greater than zero."),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            product_component.quantity = new_component_quantity

            product_component.save(
                update_fields=[
                    "quantity",
                    "updated_at",
                ]
            )

        # -------------------------------------------------
        # RAW MATERIAL QUANTITY
        # -------------------------------------------------

        if raw_material_quantity is not None:

            try:
                new_raw_material_quantity = Decimal(str(raw_material_quantity))

            except (InvalidOperation, ValueError, TypeError):

                return Response(
                    {
                        "success": False,
                        "message": ("Raw material quantity must be " "a valid number."),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if new_raw_material_quantity <= 0:

                return Response(
                    {
                        "success": False,
                        "message": (
                            "Raw material quantity must be " "greater than zero."
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            product_raw_material.quantity = new_raw_material_quantity

            product_raw_material.save(
                update_fields=[
                    "quantity",
                    "updated_at",
                ]
            )

        # -------------------------------------------------
        # BOM DETAILS
        # -------------------------------------------------

        allowed_fields = [
            "bom_name",
            "part_number",
            "manufacturer",
            "supplier",
            "lead_time",
            "remarks",
            "is_active",
        ]

        for field in allowed_fields:

            if field in request.data:

                setattr(
                    bom,
                    field,
                    request.data[field],
                )

        # -------------------------------------------------
        # UPDATE UNIT COST
        # -------------------------------------------------

        raw_material_stock = (
            RawMaterialWarehouseStock.objects.filter(
                raw_material=bom.raw_material,
                is_active=True,
            )
            .order_by("-id")
            .first()
        )

        if raw_material_stock:

            unit_price = raw_material_stock.unit_cost

            if unit_price is not None:

                bom.unit_cost = Decimal(str(unit_price))

        bom.save()

        # -------------------------------------------------
        # CALCULATE TOTAL PRICE
        # -------------------------------------------------

        final_raw_material_quantity = product_raw_material.quantity

        unit_price = Decimal(str(bom.unit_cost))

        total_price = final_raw_material_quantity * unit_price

        serializer = ProductRawMaterialBOMSerializer(
            bom,
            context={"request": request},
        )

        return Response(
            {
                "success": True,
                "message": "BOM updated successfully.",
                "data": {
                    "bom_id": bom.id,
                    "product_component_id": (product_component.id),
                    "product_raw_material_id": (product_raw_material.id),
                    "component_quantity": (product_component.quantity),
                    "component_unit": (product_component.unit),
                    "raw_material_quantity": (product_raw_material.quantity),
                    "raw_material_unit": (bom.raw_material.unit),
                    "unit_price": unit_price,
                    "total_price": total_price,
                    "bom": serializer.data,
                },
            },
            status=status.HTTP_200_OK,
        )

    # ---------------------------------------------------------
    # DELETE BOM
    # ---------------------------------------------------------

    @transaction.atomic
    def delete(self, request, pk):

        bom = self.get_object(
            request,
            pk,
        )

        product = bom.product
        component = bom.component
        raw_material = bom.raw_material

        product_component = ProductComponent.objects.filter(
            product=product,
            component=component,
        ).first()

        if product_component:

            ProductRawMaterial.objects.filter(
                product_component=product_component,
                raw_material=raw_material,
            ).update(is_active=False)

            product_component.is_active = False

            product_component.save(
                update_fields=[
                    "is_active",
                    "updated_at",
                ]
            )

        bom.delete()

        return Response(
            {
                "success": True,
                "message": "BOM deleted successfully.",
            },
            status=status.HTTP_200_OK,
        )
