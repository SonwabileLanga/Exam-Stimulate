from django.http import HttpResponse
from .fastapi_app import app

def fastapi_app(request):
    """Django view to serve FastAPI app"""
    # This is a placeholder - in production, you'd want to use ASGI
    return HttpResponse("FastAPI integration - use uvicorn to run the FastAPI app directly")
