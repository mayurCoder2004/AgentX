import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models.application import Application
from app.schemas.application import (
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationResponse,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/applications",
    tags=["Applications"]
)


def _commit_or_raise(db: Session):
    try:
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        logger.exception("Application database constraint violation")

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The application conflicts with an existing database record"
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database operation failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while processing the application"
        ) from exc


@router.post(
    "/",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_application(
    application_data: ApplicationCreate,
    db: Session = Depends(get_db)
):
    existing_application = db.query(Application).filter(
        Application.name == application_data.name
    ).first()

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An application with this name already exists"
        )

    new_application = Application(
        name=application_data.name,
        description=application_data.description,
        environment=application_data.environment
    )

    db.add(new_application)
    _commit_or_raise(db)
    db.refresh(new_application)

    return new_application


@router.get(
    "/",
    response_model=list[ApplicationResponse]
)
def get_applications(db: Session = Depends(get_db)):
    return db.query(Application).order_by(
        Application.created_at.desc()
    ).all()


@router.get(
    "/{application_id}",
    response_model=ApplicationResponse
)
def get_application(
    application_id: int,
    db: Session = Depends(get_db)
):
    application = db.query(Application).filter(
        Application.id == application_id
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )

    return application


@router.put(
    "/{application_id}",
    response_model=ApplicationResponse
)
def update_application(
    application_id: int,
    application_data: ApplicationUpdate,
    db: Session = Depends(get_db)
):
    application = db.query(Application).filter(
        Application.id == application_id
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )

    update_data = application_data.model_dump(exclude_unset=True)

    if "name" in update_data and update_data["name"] is not None:
        existing_application = db.query(Application).filter(
            Application.name == update_data["name"],
            Application.id != application_id
        ).first()

        if existing_application:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An application with this name already exists"
            )

    for field, value in update_data.items():
        setattr(application, field, value)

    _commit_or_raise(db)
    db.refresh(application)

    return application


@router.delete(
    "/{application_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_application(
    application_id: int,
    db: Session = Depends(get_db)
):
    application = db.query(Application).filter(
        Application.id == application_id
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found"
        )

    db.delete(application)
    _commit_or_raise(db)

    return None
