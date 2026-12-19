from faststream.rabbit import RabbitQueue

NOTIFICATION_CREATE = RabbitQueue("notifications.create", durable=True)
