from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJtb250ZWlyb2FuZHJlYTIyNEBnbWFpbC5jb20iLCAidXNlcl9pZCI6ICIwNmQ3NGI1NDUyZWQ0NmY4YTk0NzUxN2YwY2QxMmJmYiIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJBbmRyZWFNb250ZWlybyIsICJzaWdudXBfcXVlc3Rpb24iOiAwLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4MTYwMDA4MCwgImV4cGlyeV90aW1lIjogMTc4MTYwMDA4MH1OqGJAihB-EAKXny-1mwQ2bHU-dsFRAUa-5__7urqZbj1JA27vi4fcGEDpiadF8V6nbEhZ1ojIVKdfZPdr-N8D",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_e8c6ba0836864a4d90d8a55aed737ceb",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """4InzEojerfuTplFWbvVEjWZnD9GwwvIvU39rnn9Ugwc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """4InzEojerfuTplFWbvVEjWZnD9GwwvIvU39rnn9Ugwc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_schedules(
    request: Request,
    db: Session,
):

    query = db.query(models.Schedules)

    schedules_all = query.all()
    schedules_all = (
        [new_data.to_dict() for new_data in schedules_all]
        if schedules_all
        else schedules_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"schedules_all": schedules_all},
    }
    return res


async def get_devices(
    request: Request,
    db: Session,
):

    query = db.query(models.Devices)

    devices_all = query.all()
    devices_all = (
        [new_data.to_dict() for new_data in devices_all] if devices_all else devices_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_all": devices_all},
    }
    return res


async def post_schedules(
    request: Request,
    db: Session,
    raw_data: schemas.PostSchedules,
):
    device_id: Union[int, float] = raw_data.device_id
    action: str = raw_data.action
    scheduled_time: str = convert_to_datetime(raw_data.scheduled_time)
    day_pattern: str = raw_data.day_pattern
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "action": action,
        "device_id": device_id,
        "is_active": is_active,
        "day_pattern": day_pattern,
        "created_at_dt": created_at_dt,
        "scheduled_time": scheduled_time,
    }
    new_schedules = models.Schedules(**record_to_be_added)
    db.add(new_schedules)
    db.commit()
    db.refresh(new_schedules)
    schedules_inserted_record = new_schedules.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"schedules_inserted_record": schedules_inserted_record},
    }
    return res


async def put_schedules_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSchedulesId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    action: str = raw_data.action
    scheduled_time: str = convert_to_datetime(raw_data.scheduled_time)
    day_pattern: str = raw_data.day_pattern
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Schedules)
    query = query.filter(and_(models.Schedules.id == id))
    schedules_edited_record = query.first()

    if schedules_edited_record:
        for key, value in {
            "id": id,
            "action": action,
            "device_id": device_id,
            "is_active": is_active,
            "day_pattern": day_pattern,
            "created_at_dt": created_at_dt,
            "scheduled_time": scheduled_time,
        }.items():
            setattr(schedules_edited_record, key, value)

        db.commit()

        db.refresh(schedules_edited_record)

        schedules_edited_record = (
            schedules_edited_record.to_dict()
            if hasattr(schedules_edited_record, "to_dict")
            else vars(schedules_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"schedules_edited_record": schedules_edited_record},
    }
    return res


async def get_devices_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))

    devices_one = query.first()

    devices_one = (
        (
            devices_one.to_dict()
            if hasattr(devices_one, "to_dict")
            else vars(devices_one)
        )
        if devices_one
        else devices_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_one": devices_one},
    }
    return res


async def get_event_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.EventLogs)

    event_logs_all = query.all()
    event_logs_all = (
        [new_data.to_dict() for new_data in event_logs_all]
        if event_logs_all
        else event_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_logs_all": event_logs_all},
    }
    return res


async def get_event_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventLogs)
    query = query.filter(and_(models.EventLogs.id == id))

    event_logs_one = query.first()

    event_logs_one = (
        (
            event_logs_one.to_dict()
            if hasattr(event_logs_one, "to_dict")
            else vars(event_logs_one)
        )
        if event_logs_one
        else event_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_logs_one": event_logs_one},
    }
    return res


async def delete_status_flags_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StatusFlags)
    query = query.filter(and_(models.StatusFlags.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        status_flags_deleted = record_to_delete.to_dict()
    else:
        status_flags_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"status_flags_deleted": status_flags_deleted},
    }
    return res


async def post_devices(
    request: Request,
    db: Session,
    raw_data: schemas.PostDevices,
):
    device_id: str = raw_data.device_id
    label: str = raw_data.label
    is_running: Union[int, float] = raw_data.is_running
    signal_strength: Union[int, float] = raw_data.signal_strength
    last_seen_at_dt: str = convert_to_datetime(raw_data.last_seen_at_dt)

    record_to_be_added = {
        "label": label,
        "device_id": device_id,
        "is_running": is_running,
        "last_seen_at_dt": last_seen_at_dt,
        "signal_strength": signal_strength,
    }
    new_devices = models.Devices(**record_to_be_added)
    db.add(new_devices)
    db.commit()
    db.refresh(new_devices)
    devices_inserted_record = new_devices.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_inserted_record": devices_inserted_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_status_flags(
    request: Request,
    db: Session,
):

    query = db.query(models.StatusFlags)

    status_flags_all = query.all()
    status_flags_all = (
        [new_data.to_dict() for new_data in status_flags_all]
        if status_flags_all
        else status_flags_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"status_flags_all": status_flags_all},
    }
    return res


async def get_status_flags_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StatusFlags)
    query = query.filter(and_(models.StatusFlags.id == id))

    status_flags_one = query.first()

    status_flags_one = (
        (
            status_flags_one.to_dict()
            if hasattr(status_flags_one, "to_dict")
            else vars(status_flags_one)
        )
        if status_flags_one
        else status_flags_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"status_flags_one": status_flags_one},
    }
    return res


async def post_status_flags(
    request: Request,
    db: Session,
    raw_data: schemas.PostStatusFlags,
):
    device_id: Union[int, float] = raw_data.device_id
    flag_index: Union[int, float] = raw_data.flag_index
    flag_label: str = raw_data.flag_label
    flag_value: Union[int, float] = raw_data.flag_value
    severity: str = raw_data.severity
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "severity": severity,
        "device_id": device_id,
        "flag_index": flag_index,
        "flag_label": flag_label,
        "flag_value": flag_value,
        "updated_at_dt": updated_at_dt,
    }
    new_status_flags = models.StatusFlags(**record_to_be_added)
    db.add(new_status_flags)
    db.commit()
    db.refresh(new_status_flags)
    status_flags_inserted_record = new_status_flags.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"status_flags_inserted_record": status_flags_inserted_record},
    }
    return res


async def put_status_flags_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStatusFlagsId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    flag_index: Union[int, float] = raw_data.flag_index
    flag_label: str = raw_data.flag_label
    flag_value: Union[int, float] = raw_data.flag_value
    severity: str = raw_data.severity
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.StatusFlags)
    query = query.filter(and_(models.StatusFlags.id == id))
    status_flags_edited_record = query.first()

    if status_flags_edited_record:
        for key, value in {
            "id": id,
            "severity": severity,
            "device_id": device_id,
            "flag_index": flag_index,
            "flag_label": flag_label,
            "flag_value": flag_value,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(status_flags_edited_record, key, value)

        db.commit()

        db.refresh(status_flags_edited_record)

        status_flags_edited_record = (
            status_flags_edited_record.to_dict()
            if hasattr(status_flags_edited_record, "to_dict")
            else vars(status_flags_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"status_flags_edited_record": status_flags_edited_record},
    }
    return res


async def get_schedules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Schedules)
    query = query.filter(and_(models.Schedules.id == id))

    schedules_one = query.first()

    schedules_one = (
        (
            schedules_one.to_dict()
            if hasattr(schedules_one, "to_dict")
            else vars(schedules_one)
        )
        if schedules_one
        else schedules_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"schedules_one": schedules_one},
    }
    return res


async def post_event_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostEventLogs,
):
    device_id: Union[int, float] = raw_data.device_id
    user_id: Union[int, float] = raw_data.user_id
    event_type: str = raw_data.event_type
    event_detail: str = raw_data.event_detail
    occurred_at_dt: str = convert_to_datetime(raw_data.occurred_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "device_id": device_id,
        "event_type": event_type,
        "event_detail": event_detail,
        "occurred_at_dt": occurred_at_dt,
    }
    new_event_logs = models.EventLogs(**record_to_be_added)
    db.add(new_event_logs)
    db.commit()
    db.refresh(new_event_logs)
    event_logs_inserted_record = new_event_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_logs_inserted_record": event_logs_inserted_record},
    }
    return res


async def put_event_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEventLogsId,
):
    id: str = raw_data.id
    device_id: Union[int, float] = raw_data.device_id
    user_id: Union[int, float] = raw_data.user_id
    event_type: str = raw_data.event_type
    event_detail: str = raw_data.event_detail
    occurred_at_dt: str = convert_to_datetime(raw_data.occurred_at_dt)

    query = db.query(models.EventLogs)
    query = query.filter(and_(models.EventLogs.id == id))
    event_logs_edited_record = query.first()

    if event_logs_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "device_id": device_id,
            "event_type": event_type,
            "event_detail": event_detail,
            "occurred_at_dt": occurred_at_dt,
        }.items():
            setattr(event_logs_edited_record, key, value)

        db.commit()

        db.refresh(event_logs_edited_record)

        event_logs_edited_record = (
            event_logs_edited_record.to_dict()
            if hasattr(event_logs_edited_record, "to_dict")
            else vars(event_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_logs_edited_record": event_logs_edited_record},
    }
    return res


async def delete_event_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventLogs)
    query = query.filter(and_(models.EventLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        event_logs_deleted = record_to_delete.to_dict()
    else:
        event_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_logs_deleted": event_logs_deleted},
    }
    return res


async def put_devices_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutDevicesId,
):
    id: str = raw_data.id
    device_id: str = raw_data.device_id
    label: str = raw_data.label
    is_running: Union[int, float] = raw_data.is_running
    signal_strength: Union[int, float] = raw_data.signal_strength
    last_seen_at_dt: str = convert_to_datetime(raw_data.last_seen_at_dt)

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))
    devices_edited_record = query.first()

    if devices_edited_record:
        for key, value in {
            "id": id,
            "label": label,
            "device_id": device_id,
            "is_running": is_running,
            "last_seen_at_dt": last_seen_at_dt,
            "signal_strength": signal_strength,
        }.items():
            setattr(devices_edited_record, key, value)

        db.commit()

        db.refresh(devices_edited_record)

        devices_edited_record = (
            devices_edited_record.to_dict()
            if hasattr(devices_edited_record, "to_dict")
            else vars(devices_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_edited_record": devices_edited_record},
    }
    return res


async def delete_devices_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Devices)
    query = query.filter(and_(models.Devices.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        devices_deleted = record_to_delete.to_dict()
    else:
        devices_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"devices_deleted": devices_deleted},
    }
    return res


async def delete_schedules_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Schedules)
    query = query.filter(and_(models.Schedules.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        schedules_deleted = record_to_delete.to_dict()
    else:
        schedules_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"schedules_deleted": schedules_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """4InzEojerfuTplFWbvVEjWZnD9GwwvIvU39rnn9Ugwc=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
