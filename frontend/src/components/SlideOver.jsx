/**
 * =============================================================================
 * VICS - COMPOSANT : PANNEAU LATÉRAL CONTEXTUEL (SlideOver)
 * =============================================================================
 * Panneau qui s'ouvre depuis la droite de l'écran pour afficher le détail
 * d'une institution (historique, Intelligence de Terrain, export PDF, etc.)
 * sans quitter la vue principale.
 *
 * Props :
 *   - isOpen   : booléen contrôlant l'affichage du panneau
 *   - onClose  : callback appelé lors de la fermeture (clic backdrop ou bouton ×)
 *   - title    : titre principal affiché en haut du panneau
 *   - subtitle : sous-titre optionnel (ex: nom du district)
 *   - children : contenu dynamique injecté dans le corps du panneau
 * =============================================================================
 */

import React, { useEffect } from 'react';
import { X } from 'lucide-react';

const SlideOver = ({ isOpen, onClose, title, subtitle, children }) => {

  /**
   * Désactive le défilement sur le body lorsque le panneau est ouvert,
   * pour éviter un scroll simultané fond + panneau.
   * Nettoie l'effet à la fermeture (ou au démontage du composant).
   */
  useEffect(() => {
    document.body.style.overflow = isOpen ? 'hidden' : 'unset';
    return () => { document.body.style.overflow = 'unset'; };
  }, [isOpen]);

  // Ne rien rendre si le panneau est fermé (optimisation DOM)
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-hidden">
      <div className="absolute inset-0 overflow-hidden">

        {/* Arrière-plan semi-transparent — clic pour fermer */}
        <div
          className="absolute inset-0 bg-slate-900/40 backdrop-blur-sm transition-opacity"
          onClick={onClose}
        />

        {/* Conteneur du panneau (aligné à droite, largeur max 2xl) */}
        <div className="pointer-events-none fixed inset-y-0 right-0 flex max-w-full pl-10">
          <div className="pointer-events-auto w-screen max-w-2xl transform transition-all animate-in slide-in-from-right duration-500 ease-in-out">
            <div className="flex h-full flex-col overflow-y-scroll bg-white dark:bg-slate-900 shadow-2xl border-l border-slate-200 dark:border-slate-800">

              {/* En-tête : titre, sous-titre et bouton de fermeture */}
              <div className="bg-slate-50 dark:bg-slate-950 px-6 py-6 sm:px-8 border-b border-slate-200 dark:border-slate-800">
                <div className="flex items-start justify-between">
                  <div className="space-y-1">
                    <h2 className="text-2xl font-black text-slate-800 dark:text-white uppercase tracking-tight">
                      {title}
                    </h2>
                    {subtitle && (
                      <p className="text-sm font-bold text-slate-400">
                        {subtitle}
                      </p>
                    )}
                  </div>

                  {/* Bouton fermeture (×) */}
                  <div className="ml-3 flex h-7 items-center">
                    <button
                      type="button"
                      aria-label="Fermer le panneau"
                      className="rounded-xl bg-white dark:bg-slate-800 p-2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 focus:outline-none focus:ring-2 focus:ring-primary-500/20 transition-all border border-slate-200 dark:border-slate-700 shadow-sm"
                      onClick={onClose}
                    >
                      <X className="h-6 w-6" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </div>

              {/* Corps du panneau : contenu dynamique (children) */}
              <div className="relative flex-1 px-6 py-8 sm:px-8">
                {children}
              </div>

            </div>
          </div>
        </div>

      </div>
    </div>
  );
};

export default SlideOver;
