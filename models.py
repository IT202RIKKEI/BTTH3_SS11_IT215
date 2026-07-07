import enum
from database import Base
from sqlalchemy import Column, Integer, String, Enum

# Định nghĩa Enum cho trạng thái thiết bị


class DeviceStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class MedicalDeviceModel(Base):
    __tablename__ = "medical_devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_code = Column(String(50), unique=True, nullable=False)
    device_name = Column(String(255), nullable=False)
    department = Column(String(100), nullable=False)
    # Cấu hình ENUM dưới MySQL, mặc định là ACTIVE
    status = Column(Enum(DeviceStatus),
                    default=DeviceStatus.ACTIVE, nullable=False)
