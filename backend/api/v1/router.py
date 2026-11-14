import uuid

from fastapi import APIRouter, HTTPException, status

from backend.dependencies.auth import (
    CurrentPrincipalDep,
)
from backend.dependencies.notifications import (
    NotificationServiceDep,
)
from backend.schemas.notification import (
    NotificationSchema,
    NotificationUpdateSchema,
)

notification_router = APIRouter(
    tags=["Notifications"],
)


@notification_router.get(
    "/",
    response_model=list[NotificationSchema],
)
async def get_notifications(
    notification_service: NotificationServiceDep,
    principal: CurrentPrincipalDep,
) -> list[NotificationSchema]:
    notifications = await notification_service.get_notifications_by_recipient_id(
        recipient_id=principal.user_id,
    )

    return [
        NotificationSchema.model_validate(notification)
        for notification in notifications
    ]


@notification_router.patch(
    "/{notification_id}/read",
    response_model=NotificationUpdateSchema,
)
async def mark_notification_as_read(
    notification_id: uuid.UUID,
    notification_service: NotificationServiceDep,
    principal: CurrentPrincipalDep,
) -> NotificationUpdateSchema:
    notification = await notification_service.mark_notification_as_read(
        notification_id=notification_id,
        recipient_id=principal.user_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    return NotificationUpdateSchema(is_read=True)
