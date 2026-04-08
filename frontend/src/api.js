/**
 * =============================================================================
 * VICS - CLIENT HTTP (Axios)
 * =============================================================================
 * Ce module centralise tous les appels API vers le backend FastAPI.
 * Il injecte automatiquement le token JWT dans chaque requête via un intercepteur.
 *
 * Point d'entrée API : VITE_API_URL (défini dans .env) ou http://localhost:8000 par défaut.
 * =============================================================================
 */

import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Instance Axios configurée avec l'URL de base
const api = axios.create({ baseURL: API_BASE_URL });

// Intercepteur : injecte le JWT Bearer token dans toutes les requêtes sortantes
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/**
 * Nettoie les paramètres de filtre avant de les envoyer à l'API.
 * Supprime les valeurs vides ('', null, undefined) pour ne pas polluer les URLs.
 */
const cleanParams = (params) => {
  return Object.fromEntries(
    Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
  );
};


// =============================================================================
// AUTHENTIFICATION
// =============================================================================

/** Effectue la connexion et retourne le token JWT. */
export const login = async (username, password) => {
  const formData = new URLSearchParams();
  formData.append('username', username);
  formData.append('password', password);
  const response = await api.post('/token', formData);
  return response.data;
};


// =============================================================================
// FILTRES & KPIs (Tableau de Bord)
// =============================================================================

/** Récupère les options de filtrage disponibles (en cascade, avec RBAC). */
export const fetchFilterOptions = async (currentFilters = {}) => {
  const { data } = await api.get('/api/kpis/filters', { params: cleanParams(currentFilters) });
  return data;
};

/** CA total + tendance YoY selon les filtres actifs. */
export const fetchTotalCA = async (filters = {}) => {
  const { data } = await api.get('/api/kpis/total-ca', { params: cleanParams(filters) });
  return data;
};

/** Parts de marché par distributeur (value = montant | volume = nb lots). */
export const fetchMarketShare = async (filters = {}, metric = 'value') => {
  const { data } = await api.get('/api/kpis/market-share', {
    params: { ...cleanParams(filters), metric },
  });
  return data;
};

/** Taux de succès par famille de produits. */
export const fetchSuccessRate = async (filters = {}) => {
  const { data } = await api.get('/api/kpis/success-rate', { params: cleanParams(filters) });
  return data;
};

/** Calendrier de chasse : opportunités prédictives triées par urgence. */
export const fetchHuntingCalendar = async () => {
  const { data } = await api.get('/api/kpis/hunting-calendar');
  return data;
};


// =============================================================================
// IMPORT DE DONNÉES (Appels d'Offres)
// =============================================================================

/** Analyse un fichier PV et retourne la prévisualisation ligne par ligne. */
export const preAnalyzeTenderFile = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await api.post('/api/tenders/pre-analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
};

/** Insère en base les données validées après pré-analyse. */
export const bulkInsertTenders = async (data) => {
  const response = await api.post('/api/tenders/bulk-insert', data);
  return response.data;
};

/** Liste tous les appels d'offres accessibles (filtrés par RBAC). */
export const fetchTenders = async () => {
  const { data } = await api.get('/api/tenders/');
  return data;
};


// =============================================================================
// PROFILS (Institutions & Distributeurs)
// =============================================================================

/** Profil analytique complet d'un distributeur concurrent. */
export const fetchDistributorProfile = async (id) => {
  const { data } = await api.get(`/api/distributors/${id}/profile`);
  return data;
};

/** Profil analytique complet d'un établissement de santé. */
export const fetchInstitutionProfile = async (id) => {
  const { data } = await api.get(`/api/institutions/${id}/profile`);
  return data;
};


// =============================================================================
// RAPPORTS PDF
// =============================================================================

/**
 * Télécharge le SmartBrief de Compte d'un établissement au format PDF.
 * Déclenche le téléchargement directement dans le navigateur.
 */
export const downloadBriefReport = async (institutionId, nom) => {
  const response = await api.get(`/api/reports/brief-compte/${institutionId}`, {
    responseType: 'blob',
  });
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', `SmartBrief_${nom.replace(/ /g, '_')}.pdf`);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url); // Libération de la mémoire
};


// =============================================================================
// SOUMISSIONS (Intelligence de Terrain)
// =============================================================================

/** Met à jour les données d'une soumission (note terrain, dates, estimations). */
export const updateSoumission = async (id, data) => {
  const { data: response } = await api.patch(`/api/soumissions/${id}`, data);
  return response;
};

/** Récupère toutes les soumissions d'un appel d'offre. */
export const fetchSoumissionsByTender = async (tenderId) => {
  const { data } = await api.get(`/api/soumissions/by-tender/${tenderId}`);
  return data;
};

/** Récupère toutes les données pour le Market Explorer (vue aplatie). */
export const fetchMarketData = async () => {
  const { data } = await api.get('/api/soumissions/explorer');
  return data;
};

export default api;
