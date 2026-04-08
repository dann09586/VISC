/**
 * =============================================================================
 * VICS - COMPOSANT : BARRE DE FILTRES BI (FilterBar)
 * =============================================================================
 * Barre de filtres en cascade servant à affiner l'analyse 360° du tableau de bord.
 * Chaque menu déroulant met à jour les options des autres en fonction de la sélection
 * (logique de filtrage cascade gérée côté backend via /api/kpis/filters).
 *
 * Props :
 *   - options  : { institutions, gammes, paillasses, familles, annees }
 *                 Valeurs disponibles renvoyées par l'API selon le contexte RBAC.
 *   - filters  : { institution_id, gamme, paillasse, famille, annee }
 *                 État courant des filtres actifs (géré dans le Dashboard parent).
 *   - onChange : (clé: string, valeur: string) => void
 *                 Callback appelé à chaque changement de sélection.
 *   - onClear  : () => void
 *                 Callback pour réinitialiser tous les filtres.
 * =============================================================================
 */

import React from 'react';
import { Filter, X, ChevronDown } from 'lucide-react';

/**
 * Styles réutilisables pour tous les menus déroulants.
 * Factorisé ici pour éviter la répétition dans le JSX.
 */
const SELECT_CLASSES =
  'appearance-none bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 ' +
  'rounded-xl pl-3 pr-8 py-2 text-xs font-bold text-slate-700 dark:text-slate-200 ' +
  'focus:outline-none focus:ring-2 focus:ring-primary-500/20 cursor-pointer ' +
  'shadow-sm hover:border-slate-300 transition-all';

/**
 * Composant générique d'un menu déroulant avec icône chevron.
 * Utilisé pour chaque dimension de filtre (Structure, Gamme, Paillasse, etc.)
 */
const FiltreSelect = ({ label, valeurVide, valeurActuelle, options, onChange, minWidth = '120px' }) => (
  <div className="relative group">
    <select
      className={SELECT_CLASSES}
      style={{ minWidth }}
      value={valeurActuelle || ''}
      onChange={(e) => onChange(e.target.value)}
    >
      <option value="">{valeurVide}</option>
      {options.map((opt) => (
        <option key={opt.value ?? opt} value={opt.value ?? opt}>
          {opt.label ?? opt}
        </option>
      ))}
    </select>
    {/* Icône chevron positionnée en absolu à droite du select */}
    <ChevronDown
      size={12}
      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none"
    />
  </div>
);

const FilterBar = ({ options, filters, onChange, onClear }) => {

  // On vérifie si au moins un filtre est actif (pour afficher le bouton Reset)
  const aucunFiltreActif = !filters.institution_id && !filters.famille
    && !filters.annee && !filters.gamme && !filters.paillasse;

  return (
    <div className="flex flex-wrap items-center gap-3 animate-in fade-in duration-700 bg-slate-50/50 dark:bg-slate-900/50 p-2 rounded-2xl border border-slate-200/50 dark:border-slate-800/50 backdrop-blur-sm">

      {/* Libellé de la barre de filtres */}
      <div className="flex items-center gap-2 text-slate-500 ml-2">
        <Filter size={16} className="text-primary-500" />
        <span className="text-xs font-black uppercase tracking-widest">Analyse 360° :</span>
      </div>

      {/* Filtre : Établissement / Institution */}
      <FiltreSelect
        valeurVide="Structures"
        valeurActuelle={filters.institution_id}
        options={options.institutions.map((inst) => ({ value: inst.id, label: inst.nom }))}
        onChange={(val) => onChange('institution_id', val)}
        minWidth="140px"
      />

      {/* Filtre : Gamme de produits */}
      <FiltreSelect
        valeurVide="Toutes Gammes"
        valeurActuelle={filters.gamme}
        options={options.gammes}
        onChange={(val) => onChange('gamme', val)}
      />

      {/* Filtre : Paillasse (sous-segmentation) */}
      <FiltreSelect
        valeurVide="Toutes Paillasses"
        valeurActuelle={filters.paillasse}
        options={options.paillasses}
        onChange={(val) => onChange('paillasse', val)}
      />

      {/* Filtre : Famille (CapEx / OpEx) */}
      <FiltreSelect
        valeurVide="Toutes Familles"
        valeurActuelle={filters.famille}
        options={options.familles}
        onChange={(val) => onChange('famille', val)}
      />

      {/* Filtre : Année de passation du marché */}
      <FiltreSelect
        valeurVide="Années"
        valeurActuelle={filters.annee}
        options={options.annees}
        onChange={(val) => onChange('annee', val)}
        minWidth="100px"
      />

      {/* Bouton de réinitialisation — visible seulement si au moins un filtre est actif */}
      {!aucunFiltreActif && (
        <button
          onClick={onClear}
          aria-label="Réinitialiser tous les filtres"
          className="flex items-center gap-1 px-3 py-2 rounded-xl bg-red-50 dark:bg-red-500/10 text-red-600 dark:text-red-400 text-[10px] font-black uppercase hover:bg-red-100 transition-all ml-1 shadow-sm border border-red-100 dark:border-red-900/30"
        >
          <X size={12} />
          Réinitialiser
        </button>
      )}

    </div>
  );
};

export default FilterBar;
