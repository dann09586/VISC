import React, { useState, useRef } from 'react';
import { Upload, CheckCircle, AlertCircle, Loader2, Sparkles, FileText, FileSpreadsheet, File } from 'lucide-react';
import * as api from '../api';
import IngestionViewer from '../components/IngestionViewer';

const FILE_TYPES = {
  '.csv': { icon: <FileText size={20} className="text-emerald-500" />, label: 'CSV' },
  '.xlsx': { icon: <FileSpreadsheet size={20} className="text-blue-500" />, label: 'Excel' },
  '.xls': { icon: <FileSpreadsheet size={20} className="text-blue-500" />, label: 'Excel' },
  '.pdf': { icon: <File size={20} className="text-red-500" />, label: 'PDF' },
};

const UploadPage = () => {
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState('idle'); // idle | analyzing | success | error
  const [message, setMessage] = useState('');
  const [ingestionData, setIngestionData] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef(null);

  const getFileExt = (f) => f ? '.' + f.name.split('.').pop().toLowerCase() : '';
  const fileInfo = file ? FILE_TYPES[getFileExt(file)] : null;

  const handleFileSelect = (selected) => {
    if (!selected) return;
    const ext = '.' + selected.name.split('.').pop().toLowerCase();
    if (!FILE_TYPES[ext]) {
      setStatus('error');
      setMessage(`Format non supporté : ${ext}. Utilisez PDF, XLSX, XLS ou CSV.`);
      return;
    }
    setFile(selected);
    setStatus('idle');
    setMessage('');
  };

  const handleInputChange = (e) => handleFileSelect(e.target.files[0]);

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    handleFileSelect(e.dataTransfer.files[0]);
  };

  // BUG FIX #1 : utilise preAnalyzeTenderFile (POST /api/tenders/pre-analyze)
  // et non plus uploadTender (POST /api/tenders/upload qui n'existe pas)
  const handleAnalyze = async () => {
    if (!file) return;
    setStatus('analyzing');
    setMessage('');
    try {
      const result = await api.preAnalyzeTenderFile(file);
      setIngestionData(result);
      setStatus('idle');
    } catch (e) {
      console.error(e);
      setStatus('error');
      const detail = e.response?.data?.detail;
      setMessage(detail || "Impossible d'analyser le fichier. Vérifiez le format ou le contenu.");
    }
  };

  const handleIngestionSave = async (formattedData) => {
    try {
      const result = await api.bulkInsertTenders(formattedData);
      setIngestionData(null);
      setFile(null);
      if (inputRef.current) inputRef.current.value = '';
      setStatus('success');
      setMessage(result.message || `${formattedData.length} ligne(s) enregistrée(s) avec succès.`);
    } catch (err) {
      console.error(err);
      setStatus('error');
      setMessage("Erreur lors de l'enregistrement en base. Voir la console pour les détails.");
    }
  };

  const handleIngestionCancel = () => {
    setIngestionData(null);
    setStatus('idle');
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-in slide-in-from-bottom duration-500">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-800 dark:text-white">Importation de Données</h2>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Déposez vos PV d'appel d'offres — le moteur analyse et pré-remplit automatiquement.
          </p>
        </div>
        <div className="p-3 rounded-2xl bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 border border-primary-200 dark:border-primary-800/50">
          <Sparkles size={24} />
        </div>
      </div>

      {/* Drop Zone */}
      <div
        onDragEnter={() => setIsDragging(true)}
        onDragLeave={() => setIsDragging(false)}
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        className={`premium-card glass p-10 border-2 border-dashed transition-all cursor-pointer ${
          isDragging
            ? 'border-primary-400 bg-primary-50 dark:bg-primary-900/10 scale-[1.01]'
            : file
            ? 'border-emerald-400 dark:border-emerald-700 bg-emerald-50/30 dark:bg-emerald-900/10'
            : 'border-slate-300 dark:border-slate-700 hover:border-primary-400 dark:hover:border-primary-600'
        }`}
        onClick={() => inputRef.current?.click()}
      >
        <label className="flex flex-col items-center justify-center space-y-4 cursor-pointer">
          <div className={`w-16 h-16 rounded-full flex items-center justify-center shadow-inner transition-all ${
            file ? 'bg-emerald-100 dark:bg-emerald-900/20' : 'bg-primary-50 dark:bg-primary-900/10'
          }`}>
            {file ? (
              <div className="flex flex-col items-center gap-1">
                {fileInfo?.icon}
              </div>
            ) : (
              <Upload size={32} className="text-primary-500" />
            )}
          </div>
          <div className="text-center">
            {file ? (
              <>
                <p className="text-lg font-bold text-emerald-700 dark:text-emerald-400">{file.name}</p>
                <p className="text-sm text-slate-400 mt-0.5">
                  {fileInfo?.label} · {(file.size / 1024).toFixed(1)} Ko
                </p>
              </>
            ) : (
              <>
                <p className="text-lg font-semibold text-slate-700 dark:text-slate-200">
                  {isDragging ? 'Relâchez pour déposer...' : 'Glissez un fichier ici ou cliquez'}
                </p>
                <p className="text-sm text-slate-400 mt-1">Formats supportés : PDF · XLSX · XLS · CSV</p>
              </>
            )}
          </div>
          <input
            ref={inputRef}
            type="file"
            className="hidden"
            accept=".pdf,.xlsx,.xls,.csv"
            onChange={handleInputChange}
          />
        </label>
      </div>

      {/* CTA Button */}
      <div className="flex justify-center">
        <button
          onClick={handleAnalyze}
          disabled={!file || status === 'analyzing'}
          className={`btn-primary flex items-center gap-2 px-10 py-3 shadow-xl text-sm font-bold rounded-2xl transition-all ${
            !file || status === 'analyzing' ? 'opacity-50 cursor-not-allowed' : 'hover:scale-105 active:scale-95'
          }`}
        >
          {status === 'analyzing' ? (
            <><Loader2 className="animate-spin" size={20} /> Analyse en cours...</>
          ) : (
            <><Sparkles size={20} /> Analyser et Préparer l'Import</>
          )}
        </button>
      </div>

      {/* Feedback */}
      {status === 'success' && (
        <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/20 text-emerald-700 dark:text-emerald-400 flex items-center gap-3 animate-in fade-in zoom-in duration-300">
          <CheckCircle size={20} className="flex-shrink-0" />
          <span className="text-sm font-bold">{message}</span>
        </div>
      )}

      {status === 'error' && (
        <div className="p-4 rounded-xl bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/20 text-red-700 dark:text-red-400 flex items-center gap-3 animate-in fade-in zoom-in duration-300">
          <AlertCircle size={20} className="flex-shrink-0" />
          <span className="text-sm font-bold">{message}</span>
        </div>
      )}

      {/* Info Card : Structure attendue */}
      <div className="premium-card glass p-6">
        <h4 className="font-bold text-slate-800 dark:text-white mb-3 text-sm flex items-center gap-2">
          <Sparkles size={14} className="text-primary-500" />
          Colonnes reconnues automatiquement
        </h4>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-medium">
          {[
            { label: 'DESCRIPTION / LIBELLÉ', color: 'slate' },
            { label: 'GAMME / BU / PAILLASSE', color: 'blue' },
            { label: 'MONTANT / PRIX', color: 'emerald' },
            { label: 'ATTRIBUTION / STATUT', color: 'purple' },
            { label: 'DISTRIBUTEUR', color: 'orange' },
            { label: 'FAMILLE', color: 'pink' },
            { label: 'MODÈLE / MARQUE', color: 'slate' },
            { label: 'REF AO', color: 'blue' },
          ].map((col) => (
            <div
              key={col.label}
              className="px-3 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700 text-[10px] font-bold"
            >
              {col.label}
            </div>
          ))}
        </div>
      </div>

      {/* Ingestion Cockpit Modal */}
      {ingestionData && (
        <IngestionViewer
          data={ingestionData}
          onSave={handleIngestionSave}
          onCancel={handleIngestionCancel}
        />
      )}
    </div>
  );
};

export default UploadPage;
