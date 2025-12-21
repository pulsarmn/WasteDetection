import os
import shutil
import uuid
import base64
from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from ultralytics import YOLO

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


model = YOLO('best.pt')


CLASS_NAME_MAPPING = {
    'AluCan': 'Алюминиевая банка',
    'Glass': 'Стеклянная бутылка',
    'PET': 'Пластиковая бутылка (PET)',
    'HDPEM': 'Пластиковый контейнер (HDPE)',  
}


TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)


def image_to_base64(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def save_image_to_temp(image_data, extension=".jpg"):
    temp_filename = f"{uuid.uuid4()}{extension}"
    temp_path = os.path.join(TEMP_DIR, temp_filename)

    with open(temp_path, "wb") as f:
        f.write(image_data)

    return temp_path


def get_human_readable_class_name(technical_name):
    return CLASS_NAME_MAPPING.get(technical_name, technical_name)


@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/detect")
async def detect(file: UploadFile = File(...)):
    file_content = await file.read()
    file_extension = os.path.splitext(file.filename)[1] or ".jpg"
    temp_input_path = save_image_to_temp(file_content, file_extension)

    try:
        temp_output_dir = os.path.join(TEMP_DIR, "predictions", str(uuid.uuid4()))
        os.makedirs(temp_output_dir, exist_ok=True)

        results = model.predict(
            source=temp_input_path,
            save=True,
            project=os.path.join(TEMP_DIR, "predictions"),
            name=os.path.basename(temp_output_dir),
            exist_ok=True
        )

        save_dir = results[0].save_dir

        base_filename = os.path.splitext(file.filename)[0]
        annotated_filename = None
        annotated_path = None

        for f in os.listdir(save_dir):
            if f.startswith(base_filename) and f.lower().endswith(('.jpg', '.jpeg', '.png')):
                annotated_filename = f
                annotated_path = os.path.join(save_dir, f)
                break

        if annotated_path is None and os.listdir(save_dir):
            
            for f in os.listdir(save_dir):
                if f.lower().endswith(('.jpg', '.jpeg', '.png')):
                    annotated_filename = f
                    annotated_path = os.path.join(save_dir, f)
                    break

        if annotated_path is None:
            return JSONResponse(
                status_code=500,
                content={"error": "Не удалось найти аннотированное изображение"}
            )

        
        original_image_base64 = f"data:image/{file_extension[1:]};base64,{base64.b64encode(file_content).decode('utf-8')}"

        with open(annotated_path, "rb") as img_file:
            annotated_image_base64 = f"data:image/jpeg;base64,{base64.b64encode(img_file.read()).decode('utf-8')}"

        
        detections = []
        for r in results:
            if r.boxes is not None:
                for box in r.boxes:
                    technical_class = model.names[int(box.cls.item())]
                    human_class = get_human_readable_class_name(technical_class)

                    detections.append({
                        "technical_class": technical_class,  
                        "class": human_class,  
                        "confidence": round(float(box.conf.item()), 2),
                        "bbox": [round(coord, 2) for coord in box.xyxy[0].tolist()]
                    })

        
        total_objects = len(detections)
        class_counts = {}
        for det in detections:
            class_counts[det["class"]] = class_counts.get(det["class"], 0) + 1

        
        technical_class_counts = {}
        for det in detections:
            technical_class_counts[det["technical_class"]] = technical_class_counts.get(det["technical_class"], 0) + 1

        
        try:
            os.remove(temp_input_path)
            shutil.rmtree(os.path.dirname(annotated_path), ignore_errors=True)
        except:
            pass

        return JSONResponse(content={
            "original_image": original_image_base64,
            "annotated_image": annotated_image_base64,
            "detections": detections,
            "total_objects": total_objects,
            "class_counts": class_counts,
            "technical_class_counts": technical_class_counts  
        })

    except Exception as e:
        
        try:
            os.remove(temp_input_path)
        except:
            pass
        return JSONResponse(
            status_code=500,
            content={"error": f"Ошибка обработки изображения: {str(e)}"}
        )



@app.get("/class-info")
async def get_class_info():
    class_info = []

    if hasattr(model, 'names'):
        for class_id, technical_name in model.names.items():
            human_name = get_human_readable_class_name(technical_name)
            class_info.append({
                "id": int(class_id),
                "technical_name": technical_name,
                "human_name": human_name,
                "description": get_class_description(technical_name)
            })

    return JSONResponse(content={"classes": class_info})


def get_class_description(technical_name):
    descriptions = {
        'AluCan': 'Алюминиевые банки от напитков',
        'Glass': 'Стеклянные бутылки и банки',
        'PET': 'Пластиковые бутылки из полиэтилентерефталата',
        'HDPEM': 'Пластиковые контейнеры из полиэтилена высокой плотности'
    }
    return descriptions.get(technical_name, "Тип мусора")


@app.post("/cleanup")
async def cleanup():
    try:
        if os.path.exists(TEMP_DIR):
            shutil.rmtree(TEMP_DIR)
            os.makedirs(TEMP_DIR, exist_ok=True)
        return {"status": "success", "message": "Временные файлы очищены"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
