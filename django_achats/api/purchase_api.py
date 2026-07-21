from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_achats.services import PurchaseService
from django_achats.selectors import PurchaseSelector
from django_achats.serializers import (
    PurchaseListSerializer, PurchaseDetailSerializer,
    PurchaseCreateSerializer, PurchaseAddItemSerializer,
)
from django_achats.permissions import CanCreatePurchase, CanConfirmPurchase, CanCancelPurchase, CanReceivePurchase


@api_view(["POST"])
@permission_classes([IsAuthenticated, CanCreatePurchase])
def create_purchase(request):
    serializer = PurchaseCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    purchase = PurchaseService().create(
        supplier_id=serializer.validated_data.get("supplier_id"),
        supplier_name=serializer.validated_data.get("supplier_name", ""),
        created_by_id=request.user.id,
    )
    return Response(PurchaseDetailSerializer(purchase).data, status=201)


@api_view(["GET"])
def list_purchases(request):
    selector = PurchaseSelector()
    sales = selector.list_purchases(
        status=request.query_params.get("status"),
        supplier_id=request.query_params.get("supplier_id"),
    )
    return Response(PurchaseListSerializer(sales, many=True).data)


@api_view(["GET"])
def get_purchase(request, purchase_id: int):
    purchase = PurchaseSelector().get_by_id(purchase_id)
    if not purchase:
        return Response({"error": "Purchase not found"}, status=404)
    return Response(PurchaseDetailSerializer(purchase).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated, CanConfirmPurchase])
def confirm_purchase(request, purchase_id: int):
    try:
        purchase = PurchaseService().confirm(purchase_id, performed_by_id=request.user.id)
        return Response(PurchaseDetailSerializer(purchase).data)
    except Exception as e:
        return Response({"error": str(e)}, status=400)


@api_view(["POST"])
@permission_classes([IsAuthenticated, CanReceivePurchase])
def receive_purchase(request, purchase_id: int):
    try:
        purchase = PurchaseService().mark_received(purchase_id, performed_by_id=request.user.id)
        return Response(PurchaseDetailSerializer(purchase).data)
    except Exception as e:
        return Response({"error": str(e)}, status=400)


@api_view(["POST"])
@permission_classes([IsAuthenticated, CanCancelPurchase])
def cancel_purchase(request, purchase_id: int):
    reason = request.data.get("reason", "")
    try:
        purchase = PurchaseService().cancel(purchase_id, reason=reason, performed_by_id=request.user.id)
        return Response(PurchaseDetailSerializer(purchase).data)
    except Exception as e:
        return Response({"error": str(e)}, status=400)


@api_view(["GET"])
def dashboard_stats(request):
    return Response(PurchaseSelector().get_dashboard_stats())
