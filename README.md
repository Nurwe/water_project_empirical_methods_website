# The Economics of Water Scarcity - PS3 and PS4

This repository contains all data and code used to replicate and extend the results of:

Frost, J., Madeira, C., & Martínez-Jaramillo, S. (2025). The economics of water scarcity (BIS Working Papers No. 1314). Bank for International Settlements. https://www.bis.org/publ/work1314.htm,

together with the code of our interactive website (PS4), which presents the paper, our replication and our extension: https://water-project-empirical-methods.streamlit.app/

Authors:

-Aragona Nicholas

-Cayanga Juan Luis

-Joho Severin Andrin

-Pross Kaito Roland

## Structure of the repository

### Replication and extension (PS3)

Data files and R code for the replication and the extension (PS3) can be found under the folder "PS3_files".

#### Rscript.R

The R file "Rscript.R" contains the entire code used for the replication and extension process. The file can be run from top to bottom and include:

-Cleaning of the raw data files provided by the authors' Replication Package. The replication package is available at https://reproducibility.worldbank.org/catalog/393

-Model estimation(s) to recreate the table in the original paper

-Creation of the figure used in the report

-Cleaning of other data files used for our extension of the paper

-Model estimation(s) as part of the extension

#### Data 

The folder "Data" is organized as follows:

-"Paperdata": subfolder containing all data files provided by the original paper's replication package to recreate the authors' results

-"Externaldata": subfolder containing all data files retrieved by us to conduct our extension

#### Figures

The folder "figures" contains the figure produced by "Rscript.R", used in the report.

## How to run
Set the working directory to the folder "PS3_files" and run "Rscript.R" (tested with R 4.5.2). The large AQUASTAT CSV is stored with Git LFS; it is included in the "Download ZIP" archive, or clone the repo with Git LFS installed.

## Website (PS4)

Live site: https://water-project-empirical-methods.streamlit.app/

### Structure

- `app.py` (in the main folder): starts the website. Streamlit Community Cloud runs this file, which loads `PS_4/app.py`.
- `requirements.txt`: Python packages the website needs.
- `PS_4/app.py`: layout of the website, with its five tabs (The Paper, Explore the Data, Paper's Results, Our Extension, Questions), the charts and the interactive parts.
- `PS_4/site_content.py`: the longer texts, the regression tables and the answers to the exam-style questions.
- `PS_4/style.css`: the look of the website (fonts, colours, tables).
- `PS_4/figures`: the two diagrams used in Question 3.
- `PS_4/data`: the data files the website reads. They are built from the files in `PS3_files` by two scripts:
  - `PS_4/prepare_data.py` builds `panel.csv` (all countries and years, for the map and the charts).
  - `PS_4/prepare_results.R` runs `PS3_files/Rscript.R` unchanged and saves the regression results (`paper_*.csv` and `extension_*.csv`).

### How to run the website locally

1. Install Python (3.11 or newer) and the packages: `pip install -r requirements.txt`
2. From the main folder of the repository, run: `streamlit run app.py`
3. The website opens at http://localhost:8501

The data files are already included, so steps 1–3 are enough. Rebuild them only if the data or `Rscript.R` change. Run these from the main folder of the repository:

- `python PS_4/prepare_data.py` (also needs the package `xlrd`)
- `Rscript PS_4/prepare_results.R` (needs R and the packages used in `Rscript.R`)
