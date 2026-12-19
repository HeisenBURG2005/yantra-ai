import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Upload


def save_upload(db: Session, business_id, filename, csv_text, result):
    upload = Upload(
        business_id=business_id,
        filename=filename,
        order_count=result["summary"]["order_count"],
        csv_text=csv_text,
        result_json=json.dumps(result),
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    return upload


def list_uploads(db: Session, business_id):
    query = (
        select(Upload)
        .where(Upload.business_id == business_id)
        .order_by(Upload.id.desc())
    )
    return list(db.scalars(query))


def get_upload(db: Session, business_id, upload_id):
    query = select(Upload).where(
        Upload.id == upload_id,
        Upload.business_id == business_id,
    )
    return db.scalars(query).first()
