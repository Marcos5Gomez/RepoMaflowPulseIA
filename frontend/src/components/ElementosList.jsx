import { useState } from 'react';
import {
  DndContext,
  closestCenter,
  PointerSensor,
  useSensor,
  useSensors,
} from '@dnd-kit/core';
import {
  SortableContext,
  verticalListSortingStrategy,
  useSortable,
  arrayMove,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import MuestrasGrid from './MuestrasGrid';

const obtenerEstiloCategoria = (categoria) => {
  switch (categoria) {
    case 'Tmaquina':
      return 'bg-orange-100 text-orange-800 border-orange-300';
    case 'Tmaquina marcha':
      return 'bg-teal-100 text-teal-800 border-teal-300';
    case 'Tmanual':
    default:
      return 'bg-blue-100 text-blue-800 border-blue-300';
  }
};

/* ---------- Tarjeta individual sortable ---------- */
const SortableElemento = ({
  elem,
  esActivo,
  estaExpandido,
  onCardClick,
  onMuestraClick,
  onAnadirMuestra,
  onEditMuestra,
  onDeleteMuestra,
  onDeleteClick,
}) => {
  const {
    attributes,
    listeners,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: elem.numero });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
    zIndex: isDragging ? 50 : 'auto',
    position: 'relative',
  };

  const estiloCategoria = obtenerEstiloCategoria(elem.categoria);
  const tieneMultiplesMuestras = elem.muestras.length > 1;

  return (
    <div ref={setNodeRef} style={style} className="flex flex-col">
      <div
        className={`flex items-center border border-outline-variant hover:bg-surface-container transition-all ${
          esActivo
            ? 'border-l-[3px] border-l-primary bg-white shadow-sm'
            : 'bg-surface-container-low'
        }`}
      >
        {/* Handle de arrastre */}
        <div
          {...attributes}
          {...listeners}
          className="px-2 py-4 cursor-grab active:cursor-grabbing text-outline-variant hover:text-on-surface-variant transition-colors shrink-0 touch-none"
          title="Arrastrar para reordenar"
        >
          <span className="material-symbols-outlined text-[20px] select-none">drag_indicator</span>
        </div>

        {/* Cuerpo clicable */}
        <div
          className={`flex-grow flex items-center p-4 pl-1 ${tieneMultiplesMuestras ? 'cursor-pointer' : 'cursor-default'}`}
          onClick={onCardClick}
        >
          {/* Número y conteo */}
          <div className="w-14 flex flex-col shrink-0">
            <div className="text-on-surface-variant font-label-md">
              {String(elem.numero).padStart(2, '0')}
            </div>
            {tieneMultiplesMuestras && (
              <div className="text-[10px] text-outline-variant font-medium">
                {elem.muestras.length} muestras
              </div>
            )}
          </div>

          {/* Descripción y badges */}
          <div className="flex-grow">
            <h3 className="font-headline-md text-[16px] leading-tight mb-1 text-on-surface">
              {elem.elemento}
            </h3>
            <div className="flex items-center gap-4">
              <span className="font-label-sm text-outline">
                ID: {String(elem.numero).padStart(2, '0')}-MC
              </span>
              <div className="flex gap-2 flex-wrap">
                <span className={`px-2 py-0.5 border text-[10px] font-bold uppercase tracking-wider ${estiloCategoria}`}>
                  {elem.categoria}
                </span>
                {elem.categoria === 'Tmaquina marcha' && elem.grupo_simultaneo != null && (
                  <span className="px-2 py-0.5 border text-[10px] font-bold uppercase tracking-wider bg-teal-700 text-white border-teal-800">
                    ⇄ G{elem.grupo_simultaneo}
                  </span>
                )}
                <span className={`px-2 py-0.5 border text-[10px] font-bold uppercase tracking-wider ${
                  elem.tipo_frecuencia === 'frecuencial'
                    ? 'bg-purple-100 text-purple-800 border-purple-300'
                    : 'bg-gray-100 text-gray-600 border-gray-300'
                }`}>
                  {elem.tipo_frecuencia === 'frecuencial' ? '↺ Frecuencial' : '◆ Básico'}
                </span>
              </div>
            </div>
          </div>

          {/* Tiempo y eliminar */}
          <div className="flex items-center gap-4 shrink-0 ml-4">
            <div className="text-right">
              <span className="font-display-lg text-[24px] font-black block leading-none text-on-surface">
                {(tieneMultiplesMuestras ? elem.duracion_promedio : elem.muestras[0].duracion).toFixed(1)}
                <span className="text-[12px] font-medium text-on-surface-variant ml-1 font-body-md">SEG</span>
              </span>
            </div>
            <button
              type="button"
              className="p-1.5 text-on-surface-variant hover:text-red-600 hover:bg-red-50 rounded-full transition-colors cursor-pointer flex items-center justify-center"
              onClick={(e) => {
                e.stopPropagation();
                onDeleteClick && onDeleteClick(elem);
              }}
              title="Eliminar elemento"
            >
              <span className="material-symbols-outlined text-[18px]">delete</span>
            </button>
          </div>
        </div>
      </div>

      {/* Grid de muestras expandible */}
      <div className={`overflow-hidden transition-all duration-300 ease-in-out ${estaExpandido && tieneMultiplesMuestras ? 'max-h-[500px] opacity-100 py-2' : 'max-h-0 opacity-0'}`}>
        {tieneMultiplesMuestras && (
          <MuestrasGrid
            muestras={elem.muestras}
            onMuestraClick={(muestra) => onMuestraClick && onMuestraClick(muestra, elem)}
            onAnadirMuestra={() => onAnadirMuestra && onAnadirMuestra(elem)}
            onEditMuestra={(muestra) => onEditMuestra && onEditMuestra(muestra, elem)}
            onDeleteMuestra={(muestra) => onDeleteMuestra && onDeleteMuestra(muestra, elem)}
          />
        )}
      </div>
    </div>
  );
};

/* ---------- Lista principal ---------- */
const ElementosList = ({
  elementos = [],
  elementoSeleccionado = null,
  onElementoClick,
  onMuestraClick,
  onAnadirMuestra,
  onEditMuestra,
  onDeleteMuestra,
  onExportar,
  onAddClick,
  onDeleteClick,
  onReorder,
}) => {
  const [expandido, setExpandido] = useState(null);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } })
  );

  const handleDragEnd = (event) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;
    const oldIndex = elementos.findIndex((e) => e.numero === active.id);
    const newIndex = elementos.findIndex((e) => e.numero === over.id);
    onReorder && onReorder(arrayMove(elementos, oldIndex, newIndex));
  };

  return (
    <section className="w-[60%] flex flex-col bg-white border-r border-outline-variant text-left">
      {/* Header */}
      <header className="flex justify-between items-center px-6 py-4 border-b border-outline-variant bg-surface-container-low shrink-0">
        <div className="flex gap-2">
          <button
            type="button"
            className="flex items-center gap-2 px-4 py-2 border border-outline text-on-surface font-bold text-label-sm hover:bg-surface-container transition-all"
            onClick={onExportar}
          >
            <span className="material-symbols-outlined text-[18px]">ios_share</span>
            EXPORTAR
          </button>
        </div>
        <button
          type="button"
          className="flex items-center gap-2 px-6 py-2 bg-on-surface text-white font-bold text-label-sm hover:bg-primary transition-all rounded-sm cursor-pointer"
          onClick={onAddClick}
        >
          <span className="material-symbols-outlined text-[18px]">add</span>
          +ELEMENTO
        </button>
      </header>

      {/* Lista */}
      <div className="flex-grow overflow-y-auto custom-scroll p-4 bg-surface-container-lowest">
        {elementos.length === 0 ? (
          <div className="p-8 text-center text-on-surface-variant font-body-md">
            No hay elementos identificados.
          </div>
        ) : (
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
            <SortableContext items={elementos.map((e) => e.numero)} strategy={verticalListSortingStrategy}>
              <div className="space-y-3">
                {elementos.map((elem) => {
                  const esActivo = elementoSeleccionado && elementoSeleccionado.numero === elem.numero;
                  const estaExpandido = expandido === elem.numero;
                  const tieneMultiplesMuestras = elem.muestras.length > 1;

                  const handleCardClick = () => {
                    if (!tieneMultiplesMuestras) {
                      onElementoClick && onElementoClick(elem);
                      return;
                    }
                    if (estaExpandido) {
                      setExpandido(null);
                    } else {
                      setExpandido(elem.numero);
                      onElementoClick && onElementoClick(elem);
                    }
                  };

                  return (
                    <SortableElemento
                      key={elem.numero}
                      elem={elem}
                      esActivo={esActivo}
                      estaExpandido={estaExpandido}
                      onCardClick={handleCardClick}
                      onMuestraClick={onMuestraClick}
                      onAnadirMuestra={onAnadirMuestra}
                      onEditMuestra={onEditMuestra}
                      onDeleteMuestra={onDeleteMuestra}
                      onDeleteClick={onDeleteClick}
                    />
                  );
                })}
              </div>
            </SortableContext>
          </DndContext>
        )}
      </div>

      {/* Footer */}
      <footer className="h-14 bg-on-surface flex items-center px-8 gap-12 shrink-0 select-none">
        <div className="w-px h-6 bg-outline-variant/20"></div>
      </footer>
    </section>
  );
};

export default ElementosList;
