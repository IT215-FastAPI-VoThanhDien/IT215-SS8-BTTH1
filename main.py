from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1, "carrier_id": 1, "order_reference": "ORD-2026-001", 
        "total_weight": 4200, "dispatch_date": "2026-07-01", "shift": "MORNING"
    }
]

class CarrierInput(BaseModel):
    code: str
    name: str
    max_weight_capacity: int
    status: str

class ShipmentInput(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: str
    shift: str

@app.get("/carriers")
def get_carriers(keyword: str = "", status: Optional[str] = None, min_weight: Optional[int] = None):
    result = carriers
    
    if keyword:
        result = [c for c in result if keyword.lower() in c['code'].lower() or keyword.lower() in c['name'].lower()]
    if status:
        result = [c for c in result if c['status'] == status]
    if min_weight:
        result = [c for c in result if c['max_weight_capacity'] >= min_weight]

    return result

@app.post("/carriers", status_code=201)
def add_carrier(data: CarrierInput):
    if any(c['code'] == data.code for c in carriers):
        raise HTTPException(status_code=400, detail="Mã code đã tồn tại")
    if len(data.name.strip()) < 3:
        raise HTTPException(status_code=400, detail="Tên phải từ 3 ký tự trở lên")
    if data.max_weight_capacity <= 0:
        raise HTTPException(status_code=400, detail="Tải trọng phải lớn hơn 0")
    if data.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    new_carrier = {
        "id": len(carriers) + 1,
        "code": data.code,
        "name": data.name,
        "max_weight_capacity": data.max_weight_capacity,
        "status": data.status
    }
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers/{carrier_id}")
def get_carrier_by_id(carrier_id: int):
    carrier = next((c for c in carriers if c['id'] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, data: CarrierInput):
    carrier = next((c for c in carriers if c['id'] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    carrier["code"] = data.code
    carrier["name"] = data.name
    carrier["max_weight_capacity"] = data.max_weight_capacity
    carrier["status"] = data.status
    
    return carrier

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    global carriers
    carrier = next((c for c in carriers if c['id'] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    carriers = [c for c in carriers if c['id'] != carrier_id]
    return {"message": "Xóa thành công"}

@app.get("/shipments")
def get_shipments():
    return shipments

@app.post("/shipments", status_code=201)
def add_shipment(data: ShipmentInput):
    carrier = next((c for c in carriers if c['id'] == data.carrier_id), None)
    
    if not carrier:
        raise HTTPException(status_code=400, detail="Đối tác không tồn tại hợp lệ")
    if carrier['status'] != 'ACTIVE':
        raise HTTPException(status_code=400, detail="Đối tác không ở trạng thái ACTIVE")
    if data.total_weight <= 0:
        raise HTTPException(status_code=400, detail="Khối lượng phải lớn hơn 0")
    if data.total_weight > carrier['max_weight_capacity']:
        raise HTTPException(status_code=400, detail="Vượt quá tải trọng tối đa của đối tác")
    if data.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
        raise HTTPException(status_code=400, detail="Ca làm việc không hợp lệ")

    is_conflict = any(
        s['carrier_id'] == data.carrier_id and 
        s['dispatch_date'] == data.dispatch_date and 
        s['shift'] == data.shift 
        for s in shipments
    )
    if is_conflict:
        raise HTTPException(status_code=400, detail="Đối tác đã bị xếp trùng lịch trong ca này")

    new_shipment = {
        "id": len(shipments) + 1,
        "carrier_id": data.carrier_id,
        "order_reference": data.order_reference,
        "total_weight": data.total_weight,
        "dispatch_date": data.dispatch_date,
        "shift": data.shift
    }
    shipments.append(new_shipment)
    return new_shipment