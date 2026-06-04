import { useState, useEffect } from 'react';

const CATEGORIAS = [
  { value: 'Tmanual', label: 'Tmanual', color: 'bg-blue-100 text-blue-800 border-blue-300' },
  { value: 'Tmaquina', label: 'Tmaquina', color: 'bg-orange-100 text-orange-800 border-orange-300' },
  { value: 'Tmaquina marcha', label: 'Tmaquina marcha', color: 'bg-teal-100 text-teal-800 border-teal-300' },
];

const ElementoModal = ({ isOpen, onClose, onSave, elemento = null }) => {
  const [formData, setFormData] = useState({
    elemento: '',
    categoria: 'Tmanual',
    tipo_frecuencia: 'basico',
    inicio: 0,
    fin: 0,
    duracion: 0,
  });
  const [error, setError] = useState('');

  useEffect(() => {
    if (elemento) {
      const primeraMustra = elemento.muestras?.[0];
      setFormData({
        elemento: elemento.elemento || '',
        categoria: elemento.categoria || 'Tmanual',
        tipo_frecuencia: elemento.tipo_frecuencia || 'basico',
        inicio: Number(primeraMustra?.inicio_video ?? 0),
        fin: Number((primeraMustra?.inicio_video ?? 0) + (primeraMustra?.duracion ?? 0)),
        duracion: Number(primeraMustra?.duracion ?? 0),
      });
    } else {
      setFormData({ elemento: '', categoria: 'Tmanual', tipo_frecuencia: 'basico', inicio: 0, fin: 0, duracion: 0 });
    }
    setError('');
  }, [elemento, isOpen]);

  if (!isOpen) return null;

  const handleChange = (e) => {
    const { name, value } = e.target;
    setError('');

    if (name === 'elemento' || name === 'categoria' || name === 'tipo_frecuencia') {
      setFormData((prev) => ({ ...prev, [name]: value }));
      return;
    }

    const numValue = Math.max(0, parseFloat(value) || 0);
    setFormData((prev) => {
      let updated = { ...prev, [name]: numValue };
      if (name === 'inicio') {
        if (updated.fin < numValue) updated.fin = numValue;
        updated.duracion = Number((updated.fin - numValue).toFixed(1));
      } else if (name === 'fin') {
        if (numValue < updated.inicio) updated.inicio = numValue;
        updated.duracion = Number((numValue - updated.inicio).toFixed(1));
      } else if (name === 'duracion') {
        updated.fin = Number((updated.inicio + numValue).toFixed(1));
      }
      return updated;
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!formData.elemento.trim()) {
      setError('La descripción del elemento es requerida.');
      return;
    }
    if (formData.fin < formData.inicio) {
      setError('El tiempo de fin no puede ser menor que el tiempo de inicio.');
      return;
    }

    const muestra = {
      numero: 1,
      inicio_video: formData.inicio,
      duracion: formData.duracion,
    };

    onSave({
      numero: elemento ? elemento.numero : null,
      elemento: formData.elemento.trim(),
      categoria: formData.categoria,
      tipo_frecuencia: formData.tipo_frecuencia,
      muestras: [muestra],
      duracion_promedio: formData.duracion,
    });
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div
        className="w-full max-w-md bg-white rounded-xl shadow-2xl border border-outline-variant overflow-hidden flex flex-col text-left"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <header className="px-6 py-4 bg-on-surface text-white flex justify-between items-center">
          <h3 className="text-lg font-bold uppercase tracking-wider font-headline-lg">
            {elemento ? 'Editar Elemento' : 'Nuevo Elemento Manual'}
          </h3>
          <button type="button" className="text-white/75 hover:text-white transition-colors cursor-pointer" onClick={onClose}>
            <span className="material-symbols-outlined text-[24px]">close</span>
          </button>
        </header>

        {/* Form */}
        <form onSubmit={handleSubmit} className="p-6 flex flex-col gap-4">
          {error && (
            <div className="p-3 bg-red-50 text-red-900 rounded border border-red-200 text-sm font-semibold flex items-center gap-2">
              <span className="material-symbols-outlined text-[18px]">error</span>
              {error}
            </div>
          )}

          {/* Descripción */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-on-surface-variant font-label-sm">
              Descripción del Elemento
            </label>
            <input
              type="text"
              name="elemento"
              value={formData.elemento}
              onChange={handleChange}
              placeholder="Ej. Coger pieza de caja"
              maxLength={100}
              className="w-full px-3 py-2 border border-outline rounded-lg bg-surface focus:border-primary focus:outline-none transition-colors text-on-surface font-body-md"
              required
            />
          </div>

          {/* Categoría */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-on-surface-variant font-label-sm">
              Categoría
            </label>
            <div className="flex gap-2 flex-wrap">
              {CATEGORIAS.map((cat) => (
                <button
                  key={cat.value}
                  type="button"
                  onClick={() => setFormData((prev) => ({ ...prev, categoria: cat.value }))}
                  className={`px-3 py-1.5 border text-[11px] font-bold uppercase tracking-wider rounded transition-all cursor-pointer ${
                    formData.categoria === cat.value
                      ? cat.color + ' ring-2 ring-offset-1 ring-current'
                      : 'bg-gray-50 text-gray-400 border-gray-200 hover:border-gray-400'
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>
          </div>

          {/* Tipo Frecuencia */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-on-surface-variant font-label-sm">
              Tipo de Frecuencia
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setFormData((prev) => ({ ...prev, tipo_frecuencia: 'frecuencial' }))}
                className={`flex-1 px-3 py-2 border text-[11px] font-bold uppercase tracking-wider rounded transition-all cursor-pointer ${
                  formData.tipo_frecuencia === 'frecuencial'
                    ? 'bg-purple-100 text-purple-800 border-purple-300 ring-2 ring-offset-1 ring-purple-400'
                    : 'bg-gray-50 text-gray-400 border-gray-200 hover:border-gray-400'
                }`}
              >
                ↺ Frecuencial
              </button>
              <button
                type="button"
                onClick={() => setFormData((prev) => ({ ...prev, tipo_frecuencia: 'basico' }))}
                className={`flex-1 px-3 py-2 border text-[11px] font-bold uppercase tracking-wider rounded transition-all cursor-pointer ${
                  formData.tipo_frecuencia === 'basico'
                    ? 'bg-gray-200 text-gray-700 border-gray-400 ring-2 ring-offset-1 ring-gray-400'
                    : 'bg-gray-50 text-gray-400 border-gray-200 hover:border-gray-400'
                }`}
              >
                ◆ Básico
              </button>
            </div>
          </div>

          {/* Tiempos */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-on-surface-variant font-label-sm">
              Primera Muestra
            </label>
            <div className="grid grid-cols-3 gap-3">
              <div className="flex flex-col gap-1">
                <span className="text-[10px] text-outline font-medium uppercase">Inicio (s)</span>
                <input
                  type="number"
                  name="inicio"
                  value={formData.inicio}
                  onChange={handleChange}
                  step="0.1"
                  min="0"
                  className="w-full px-3 py-2 border border-outline rounded-lg bg-surface focus:border-primary focus:outline-none transition-colors text-on-surface font-data-mono"
                  required
                />
              </div>
              <div className="flex flex-col gap-1">
                <span className="text-[10px] text-outline font-medium uppercase">Fin (s)</span>
                <input
                  type="number"
                  name="fin"
                  value={formData.fin}
                  onChange={handleChange}
                  step="0.1"
                  min="0"
                  className="w-full px-3 py-2 border border-outline rounded-lg bg-surface focus:border-primary focus:outline-none transition-colors text-on-surface font-data-mono"
                  required
                />
              </div>
              <div className="flex flex-col gap-1">
                <span className="text-[10px] text-outline font-medium uppercase">Duración (s)</span>
                <input
                  type="number"
                  name="duracion"
                  value={formData.duracion}
                  onChange={handleChange}
                  step="0.1"
                  min="0"
                  className="w-full px-3 py-2 border border-outline rounded-lg bg-surface focus:border-primary focus:outline-none transition-colors text-on-surface font-data-mono"
                  required
                />
              </div>
            </div>
          </div>

          {/* Footer */}
          <footer className="mt-2 pt-4 border-t border-outline-variant flex justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 border border-outline text-on-surface font-bold text-label-sm hover:bg-surface-container transition-all rounded-lg uppercase tracking-wider cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              className="px-5 py-2 bg-on-surface hover:bg-primary text-white font-bold text-label-sm transition-all rounded-lg uppercase tracking-wider shadow-md cursor-pointer"
            >
              {elemento ? 'Guardar' : 'Añadir'}
            </button>
          </footer>
        </form>
      </div>
    </div>
  );
};

export default ElementoModal;
