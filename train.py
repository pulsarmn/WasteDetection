import os
os.environ['TORCH_FORCE_WEIGHTS_ONLY_LOAD'] = '0'
from ultralytics import YOLO


config = {
    'data': 'dataset/data.yaml',  
    'epochs': 100,  
    'imgsz': 640,  
    'batch': 24,  
    'workers': 4,  
    'device': 'cpu',
    'name': 'coursework_final_safe',
    'patience': 20,  
    'save_period': 10,  
    'pretrained': True,  

    'fliplr': 0.5,  
    'hsv_h': 0.015,  
    'hsv_s': 0.7,
    'hsv_v': 0.4,
    'degrees': 10.0,  
    'translate': 0.1,  
    'scale': 0.5,  
    'shear': 0.0,  
    'mosaic': 1.0,  
    'mixup': 0.0,  

    
    'cos_lr': True,  
    'warmup_epochs': 3,
    'optimizer': 'SGD',  
    'lr0': 0.005,  
    'momentum': 0.937,
    'weight_decay': 0.0005,

    'verbose': True,
    'exist_ok': True,
    'seed': 1234,
}

model = YOLO('yolov8m.pt')
results = model.train(**config)
