from pydantic import BaseModel
from typing import List, Optional

class Muestra(BaseModel):
    numero: int
    duracion: float
    inicio_video: float

class ElementoTrabajo(BaseModel):
    numero: int
    elemento: str
    categoria: str
    tipo_frecuencia: str = "basico"   # "frecuencial" | "basico"
    grupo_simultaneo: Optional[int] = None  # Solo para Tmaquina marcha: identifica qué elementos ocurren a la vez
    muestras: List[Muestra]
    duracion_promedio: float

class AnalisisResponse(BaseModel): 
    elementos: List[ElementoTrabajo] 
    total_elementos: int 
    duracion_total_video: float 
