from app.tasks.celery_app import celery_app


@celery_app.task
def send_realtime_notification(user_id: str, message: str) -> None:
    # Placeholder to integrate push/email/push gateway.
    print(f"[notification] to={user_id} msg={message}")
