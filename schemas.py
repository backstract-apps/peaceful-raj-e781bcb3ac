from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Devices(BaseModel):
    device_id: str
    label: str
    is_running: int
    signal_strength: int
    last_seen_at_dt: Optional[Any]=None


class ReadDevices(BaseModel):
    device_id: str
    label: str
    is_running: int
    signal_strength: int
    last_seen_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EventLogs(BaseModel):
    device_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    event_type: str
    event_detail: Optional[str]=None
    occurred_at_dt: Optional[Any]=None


class ReadEventLogs(BaseModel):
    device_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    event_type: str
    event_detail: Optional[str]=None
    occurred_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Schedules(BaseModel):
    device_id: int
    action: str
    scheduled_time: str
    day_pattern: str
    is_active: int
    created_at_dt: Optional[Any]=None


class ReadSchedules(BaseModel):
    device_id: int
    action: str
    scheduled_time: str
    day_pattern: str
    is_active: int
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class StatusFlags(BaseModel):
    device_id: int
    flag_index: int
    flag_label: str
    flag_value: int
    severity: str
    updated_at_dt: Optional[Any]=None


class ReadStatusFlags(BaseModel):
    device_id: int
    flag_index: int
    flag_label: str
    flag_value: int
    severity: str
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostSchedules(BaseModel):
    device_id: int = Field(...)
    action: str = Field(..., max_length=10)
    scheduled_time: str = Field(..., max_length=5)
    day_pattern: str = Field(..., max_length=20)
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSchedulesId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: int = Field(...)
    action: str = Field(..., max_length=10)
    scheduled_time: str = Field(..., max_length=5)
    day_pattern: str = Field(..., max_length=20)
    is_active: int = Field(...)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostDevices(BaseModel):
    device_id: str = Field(..., max_length=100)
    label: str = Field(..., max_length=100)
    is_running: int = Field(...)
    signal_strength: int = Field(...)
    last_seen_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStatusFlags(BaseModel):
    device_id: Union[int, float] = Field(...)
    flag_index: Union[int, float] = Field(...)
    flag_label: str = Field(..., max_length=100)
    flag_value: Union[int, float] = Field(...)
    severity: str = Field(..., max_length=20)
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStatusFlagsId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Union[int, float] = Field(...)
    flag_index: Union[int, float] = Field(...)
    flag_label: str = Field(..., max_length=100)
    flag_value: Union[int, float] = Field(...)
    severity: str = Field(..., max_length=20)
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEventLogs(BaseModel):
    device_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    event_type: str = Field(..., max_length=30)
    event_detail: Optional[str]=None
    occurred_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEventLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: Optional[Union[int, float]]=None
    user_id: Optional[Union[int, float]]=None
    event_type: str = Field(..., max_length=30)
    event_detail: Optional[str]=None
    occurred_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutDevicesId(BaseModel):
    id: str = Field(..., max_length=100)
    device_id: str = Field(..., max_length=100)
    label: str = Field(..., max_length=100)
    is_running: Union[int, float] = Field(...)
    signal_strength: Union[int, float] = Field(...)
    last_seen_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetDevicesIdQueryParams(BaseModel):
    """Query parameter validation for get_devices_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEventLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_event_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStatusFlagsIdQueryParams(BaseModel):
    """Query parameter validation for delete_status_flags_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStatusFlagsIdQueryParams(BaseModel):
    """Query parameter validation for get_status_flags_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSchedulesIdQueryParams(BaseModel):
    """Query parameter validation for get_schedules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEventLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_event_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteDevicesIdQueryParams(BaseModel):
    """Query parameter validation for delete_devices_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSchedulesIdQueryParams(BaseModel):
    """Query parameter validation for delete_schedules_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
