from sqlalchemy.orm import Session
from models import MedicalDeviceModel, DeviceStatus
from fastapi import HTTPException

def check_duplicate_code(db: Session, device_code: str):
    return db.query(MedicalDeviceModel).filter(MedicalDeviceModel.device_code == device_code).first()

def get_all_devices(db: Session):
    devices = db.query(MedicalDeviceModel).all()
    # 🧼 Phân rã dữ liệu từ Object ORM thành list[dict] thuần Python tại Service
    return [
        {
            "id": d.id,
            "device_code": d.device_code,
            "device_name": d.device_name,
            "department": d.department,
            "status": d.status.value if hasattr(d.status, 'value') else d.status
        }
        for d in devices
    ]

def get_device_by_id(db: Session, device_id: int):
    device = db.query(MedicalDeviceModel).filter(MedicalDeviceModel.id == device_id).first()
    if device:
        return {
            "id": device.id,
            "device_code": device.device_code,
            "device_name": device.device_name,
            "department": device.department,
            "status": device.status.value if hasattr(device.status, 'value') else device.status
        }
    return None

def create_medical_device(db: Session, device_code: str, device_name: str, department: str, status: DeviceStatus):
    # 🔍 Dùng lệnh SELECT đi trước để kiểm tra thực trạng của Database
    if check_duplicate_code(db, device_code):
        raise HTTPException(
            status_code=400,
            detail="Device code already exists"
        )
        
    try:
        new_device = MedicalDeviceModel(
            device_code=device_code,
            device_name=device_name,
            department=department,
            status=status
        )
        db.add(new_device)
        db.commit() # Thực hiện lưu transaction vĩnh viễn xuống MySQL
        db.refresh(new_device)
        return new_device
    except Exception as e:
        db.rollback() # 🪤 Hoàn tác giao dịch ngay lập tức nếu xảy ra lỗi hệ thống mạng/xung đột
        raise e