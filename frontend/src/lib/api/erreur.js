import { ApiClientError } from './client.js'

/** Message utilisateur extracted de l'enveloppe d'erreur uniforme de l'API. */
export function messageErreur(erreur, defaut = 'Une erreur est survenue. Réessayez.') {
  if (!(erreur instanceof ApiClientError)) return erreur?.message || defaut
  const codes = {
    INVALID_CREDENTIALS: 'Identifiant ou mot de passe incorrect.',
    TOO_MANY_ATTEMPTS: 'Trop de tentatives. Patientez une minute avant de réessayer.',
    AUTHENTICATION_REQUIRED: 'Votre session a expiré. Connectez-vous à nouveau.',
    INVALID_TOKEN: 'Ce lien a expiré ou n’est plus valable.',
    VALIDATION_ERROR: 'Vérifiez les champs saisis.',
  }
  return codes[erreur.code] || erreur.message || defaut
}
