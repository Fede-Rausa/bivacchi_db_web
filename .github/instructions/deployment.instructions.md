---
applyTo: "requirements.txt, .streamlit/config.toml, .github/workflows/**/*.yml"
---

# Istruzioni deploy

- L'app è Streamlit e il target di hosting è Streamlit Community Cloud;
  GitHub Pages non è adatto a eseguire un'app Python.
- Non committare segreti. In locale usa `.streamlit/secrets.toml` (ignorato da
  Git) e su Streamlit Community Cloud configura i secrets nel pannello
  dell'app.
- Mantieni le dipendenze necessarie in `requirements.txt`.
- Prima di applicare modifiche a servizi ospitati, spiega gli effetti
  previsti e attendi l'approvazione esplicita dell'utente.
- Consulta `.github/docs/architecture.md` prima di cambiare il flusso di
  deploy.
