import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset


class DatasetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        dataset_id: uuid.UUID,
        user_id: uuid.UUID,
        video_storage_key: str,
        audio_storage_key: str,
        bucket: str,
    ) -> Dataset:
        dataset = Dataset(
            id=dataset_id,
            user_id=user_id,
            video_storage_key=video_storage_key,
            audio_storage_key=audio_storage_key,
            video_url=f"supabase://{bucket}/{video_storage_key}",
            audio_url=f"supabase://{bucket}/{audio_storage_key}",
            validation_status="pending",
        )
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)
        return dataset

    def list_for_user(self, user_id: uuid.UUID) -> list[Dataset]:
        statement = select(Dataset).where(Dataset.user_id == user_id).order_by(Dataset.created_at.desc())
        return list(self.db.execute(statement).scalars().all())

    def get_for_user(self, dataset_id: uuid.UUID, user_id: uuid.UUID) -> Dataset | None:
        statement = select(Dataset).where(Dataset.id == dataset_id, Dataset.user_id == user_id)
        return self.db.execute(statement).scalar_one_or_none()

    def get_by_id(self, dataset_id: uuid.UUID) -> Dataset | None:
        return self.db.get(Dataset, dataset_id)

    def update_validation(
        self,
        dataset: Dataset,
        status: str,
        report: dict | None = None,
    ) -> Dataset:
        dataset.validation_status = status
        dataset.validation_report = report
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)
        return dataset
