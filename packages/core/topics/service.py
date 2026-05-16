from sqlalchemy.orm import Session

from packages.core.entities import TopicCreate, TopicRead, TopicStatus, TopicUpdate
from packages.storage.repositories import TopicRepository


class TopicService:
    def __init__(self, session: Session) -> None:
        self.repository = TopicRepository(session)

    def create_topic(self, payload: TopicCreate) -> TopicRead:
        topic = self.repository.create(payload)
        return TopicRead.model_validate(topic)

    def list_topics(self) -> list[TopicRead]:
        return [TopicRead.model_validate(topic) for topic in self.repository.list()]

    def get_topic(self, topic_id: int) -> TopicRead | None:
        topic = self.repository.get(topic_id)
        if topic is None:
            return None
        return TopicRead.model_validate(topic)

    def update_topic(self, topic_id: int, payload: TopicUpdate) -> TopicRead | None:
        topic = self.repository.get(topic_id)
        if topic is None:
            return None
        topic = self.repository.update(topic, payload)
        return TopicRead.model_validate(topic)

    def update_status(self, topic_id: int, status: TopicStatus) -> TopicRead | None:
        topic = self.repository.get(topic_id)
        if topic is None:
            return None
        topic = self.repository.update_status(topic, status)
        return TopicRead.model_validate(topic)
