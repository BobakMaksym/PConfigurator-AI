from fastapi import APIRouter, Response, status

router = APIRouter(
    prefix="/healthcheck",
    tags=["healthcheck"],
)


@router.get("/api")
async def health_check():
    return Response(status_code=status.HTTP_200_OK)
