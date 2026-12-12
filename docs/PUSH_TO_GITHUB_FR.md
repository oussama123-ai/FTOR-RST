# Publier FTOR-RST sur GitHub : mode d'emploi complet

Dépôt cible : https://github.com/oussama123-ai/FTOR-RST

## 0. Ce qu'il faut avoir
- Un compte GitHub et le dépôt `oussama123-ai/FTOR-RST` (il peut être vide ; s'il n'existe pas, créez-le sur github.com sans README ni licence).
- **Git** (Windows : installez *Git for Windows*, puis travaillez dans **Git Bash**), **Python 3.10+**.
- Ce dossier décompressé (`FTOR-RST/`).

## 1. Dire à git qui vous êtes (une seule fois)
```bash
git config --global user.name  "Oussama El Othmani"
git config --global user.email "votre-email-github@exemple.com"
```

## 2. Vous authentifier (GitHub n'accepte plus le mot de passe)
**Option A, jeton d'accès (le plus simple)**
1. GitHub > votre photo > *Settings* > *Developer settings* > *Personal access tokens* > *Fine-grained tokens* > *Generate new token*.
2. *Repository access* : *Only select repositories* > `FTOR-RST`. *Permissions* > *Contents* : **Read and write**.
3. Copiez le jeton (il ne s'affiche qu'une fois). Au moment du `push`, git demande un identifiant et un mot de passe : identifiant = `oussama123-ai`, mot de passe = **le jeton**.

**Option B, GitHub CLI** : `gh auth login`, puis tout se fait sans saisir de jeton.

**Option C, SSH** : après avoir ajouté votre clé SSH sur GitHub, lancez le script avec `FTOR_REMOTE=git@github.com:oussama123-ai/FTOR-RST.git bash push_to_github.sh`.

## 3. Installer et tester
```bash
cd FTOR-RST
pip install -r requirements.txt
python code/ftor_rst.py --selftest        # doit finir par "selftest OK"
python code/rigorous_eval.py selftest
```

## 4. Publier (méthode automatique)
```bash
bash push_to_github.sh "Update FTOR-RST: V4 manuscript, audit tools, figure generator"
```
Le script : teste le code, clone le dépôt, supprime les fichiers obsolètes des versions précédentes, copie les nouveaux fichiers, **refuse** de continuer si des prédictions ou des données patients sont suivies, affiche les changements, fait le commit et le push. L'historique existant est conservé. `DRY_RUN=1 bash push_to_github.sh` s'arrête avant le push pour que vous vérifiiez.

## 5. Publier (méthode manuelle, si le script ne tourne pas)
```bash
git clone https://github.com/oussama123-ai/FTOR-RST.git depot && cd depot
git rm -q --ignore-unmatch code/fill_values.py code/values_to_tex.py code/run_all.sh paper/values.txt paper/values.tex docs/CHECKLIST.md
cp -r ../FTOR-RST/. .                       # copie le contenu du dossier décompressé
rm -rf .git/../results/_unverified preds/*.csv figure_data/*.csv 2>/dev/null   # ne jamais publier ces fichiers
git add -A && git status                    # vérifiez la liste
git commit -m "Update FTOR-RST: V4 manuscript, audit tools, figure generator"
git push -u origin main                     # (ou master, selon la branche du dépôt)
```

## 6. Vérifier sur GitHub
Vous devez voir : `README.md`, `LICENSE`, `requirements.txt`, `push_to_github.sh`, `code/` (9 fichiers), `docs/`, `paper/` (main.tex, refs.tex, cover_letter.tex, figures/, graphical_abstract/, Picture1.jpg), `preds/README.md`, `figure_data/README.md`, `results/README.md`.
Vous ne devez **pas** voir : de fichiers `.csv` dans `preds/` ou `figure_data/`, le dossier `results/_unverified/`, des PDF de build (`main.pdf`).

## 7. Attention : ce qui devient public
- `paper/main.tex` contient encore des notes `\verify` (visibles seulement dans le PDF brouillon) et `docs/AUDIT_REPORT.md` décrit les contradictions à corriger. Si vous préférez ne pas l'exposer avant d'avoir tout réglé : ajoutez la ligne `docs/AUDIT_REPORT.md` à `.gitignore` avant de lancer le script, ou passez le dépôt en privé (*Settings* > *General* > *Danger Zone* > *Change visibility*) le temps de la révision.
- `paper/Picture1.jpg` est votre photo (nécessaire à la compilation). Retirez-la du dépôt public si vous ne voulez pas la publier (supprimez la biographie de `main.tex` ou utilisez un fichier de remplacement).
- Revue TFS = *single-anonymous* : le lien vers le dépôt peut figurer dans l'article.

## 8. Quand vous aurez les vrais chiffres
```bash
# 1. exportez dans le notebook : preds/*.csv, preds/miss*/..., figure_data/*.csv   (fichiers locaux, jamais publiés)
python code/verify_numbers.py preds            # Tables I-II recalculées depuis vos prédictions
python code/make_figures.py fig4               # Fig. 4 à partir de vraies données
python code/make_figures.py fig3
python code/audit_manuscript.py && python code/audit_figures.py
# 2. corrigez main.tex (chiffres, légendes), supprimez les notes \verify
bash code/build_submission.sh final            # écrit submission/ seulement si tout est cohérent
bash push_to_github.sh "Final numbers and figures from prediction files"
```
Étiquette optionnelle pour figer la version soumise : `git tag -a v1.0-submitted -m "Version submitted to IEEE TFS" && git push origin v1.0-submitted`.
Un DOI de dépôt (facultatif) s'obtient en reliant le dépôt à Zenodo (zenodo.org > GitHub) puis en créant une *Release*.

## 9. Problèmes fréquents
| Message | Cause / solution |
|---|---|
| `Authentication failed` / `Invalid username or password` | utilisez le **jeton** comme mot de passe (étape 2), pas le mot de passe du compte |
| `remote: Repository not found` | le dépôt n'existe pas ou le jeton n'y a pas accès : créez-le, ou donnez au jeton *Contents: Read and write* sur `FTOR-RST` |
| `Permission denied (publickey)` | clé SSH non ajoutée à GitHub : utilisez l'option A ou ajoutez la clé |
| `src refspec main does not match any` | la branche s'appelle `master` : le script la détecte seul ; en manuel remplacez `main` par `master` |
| `tar: command not found` ou `bash: ... not found` | travaillez dans **Git Bash** (Windows) |
| `ERROR: sensitive files are tracked` | des `.csv` de prédictions sont suivis : `git rm --cached` ces fichiers, vérifiez `.gitignore`, relancez |
| `Nothing to commit` | le dépôt est déjà à jour |
