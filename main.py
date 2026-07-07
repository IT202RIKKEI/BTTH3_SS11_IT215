from pydantic import BaseModel, Field, field_validator
from fastapi import FastAPI, status, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session
from database import engine, Base, get_db

# Nạp Model lên trước để tránh bẫy lệch Metadata khi tạo bảng
from models import MedicalDeviceModel, DeviceStatus
import hp_fn
import service as sv

app = FastAPI(title="Medical Devices Management API")

# Tự động đồng bộ và khởi tạo bảng medical_devices
Base.metadata.create_all(bind=engine)

# ==================== CONFIG QUẢN LÝ CHUỖI THÔNG BÁO ===================


class MSG:
    GET_LIST_SUCCESS = "Lấy danh sách toàn bộ thiết bị y tế thành công"
    GET_DETAIL_SUCCESS = "Lấy thông tin chi tiết thiết bị y tế thành công"
    CREATE_SUCCESS = "Thêm thiết bị y tế thành công"
    NOT_FOUND = "Device not found"


# ==================== PYDANTIC INPUT SCHEMAS ===================


class DeviceCreateSchema(BaseModel):
    device_code: str = Field(
        min_length=1, description="Mã số thiết bị định danh")
    device_name: str = Field(
        min_length=3, description="Tên thiết bị y tế bắt buộc >= 3 ký tự")
    department: str = Field(
        min_length=1, description="Khoa/Phòng sử dụng chuyên dụng")
    status: DeviceStatus = Field(
        default=DeviceStatus.ACTIVE, description="Trạng thái chỉ nhận ACTIVE hoặc INACTIVE")

    @field_validator("device_code", "device_name", "department")
    @classmethod
    def clean_spaces(cls, v: str, info) -> str:
        if not v.strip():
            raise ValueError(
                f"{info.field_name} không được phép gửi chuỗi rỗng")
        return v.strip()


# ==================== GLOBAL EXCEPTION HANDLERS ===================
@app.exception_handler(HTTPException)
def http_exception_handler(req: Request, exc: HTTPException):
    return hp_fn.create_fail_response(
        req=req,
        status_code=exc.status_code,
        message=exc.detail,
        error="Not Found" if exc.status_code == 404 else "Bad Request"
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(req: Request, exc: RequestValidationError):
    # Chặn bẫy nhập sai Enum status, tên ngắn hơn 3 ký tự hoặc để trống -> Trả cấu trúc 6 trường quy chuẩn
    return hp_fn.create_fail_response(
        req=req,
        status_code=status.HTTP_400_BAD_REQUEST,
        message="Dữ liệu đầu vào vi phạm ràng buộc logic yêu cầu",
        error=exc.errors()
    )


@app.exception_handler(Exception)
def general_exception_handler(req: Request, exc: Exception):
    # Khắc phục lỗi nghẽn mạch kết nối mạng đột xuất, bảo mật Stack Trace hệ thống
    return hp_fn.create_fail_response(
        req=req,
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Hệ thống xảy ra sự cố nghẽn mạch hoặc lỗi kết nối database bệnh viện",
        error="Internal Server Error"
    )


# ==================== API ENDPOINTS ===================

@app.post("/devices", status_code=status.HTTP_201_CREATED)
async def create_new_device_route(req: Request, device_req: DeviceCreateSchema, db: Session = Depends(get_db)):
    result = sv.create_medical_device(
        db=db,
        # Viết hoa toàn bộ mã thiết bị để dễ quản lý
        device_code=device_req.device_code.upper(),
        device_name=device_req.device_name.strip(),
        # Viết hoa chữ cái đầu của Khoa/Phòng
        department=device_req.department.title(),
        status=device_req.status
    )

    if not result:
        raise HTTPException(status_code=500, detail="Không thể tạo thiết bị")

    # Phân rã Object đơn lẻ sang Dict sạch nhằm triệt tiêu lỗi sập Pydantic
    clean_data = {
        "id": result.id,
        "device_code": result.device_code,
        "device_name": result.device_name,
        "department": result.department,
        "status": result.status.value if hasattr(result.status, 'value') else result.status
    }

    return hp_fn.create_success_response(
        req=req,
        status_code=201,
        message=MSG.CREATE_SUCCESS,
        data=clean_data
    )


@app.get("/devices", status_code=status.HTTP_200_OK)
async def get_all_devices_route(req: Request, db: Session = Depends(get_db)):
    result = sv.get_all_devices(db=db)
    return hp_fn.create_success_response(
        req=req,
        status_code=200,
        message=MSG.GET_LIST_SUCCESS,
        data=result
    )


@app.get("/devices/{device_id}", status_code=status.HTTP_200_OK)
async def get_device_detail_route(req: Request, device_id: int, db: Session = Depends(get_db)):
    result = sv.get_device_by_id(db=db, device_id=device_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=MSG.NOT_FOUND
        )

    return hp_fn.create_success_response(
        req=req,
        status_code=200,
        message=MSG.GET_DETAIL_SUCCESS,
        data=result
    )
