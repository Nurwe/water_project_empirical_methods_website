# The Economics of Water Scarcity - PS3 and PS4

This repository contains all data and code used to replicate and extend the results of:

Frost, J., Madeira, C., & Martínez-Jaramillo, S. (2025). The economics of water scarcity (BIS Working Papers No. 1314). Bank for International Settlements. https://www.bis.org/publ/work1314.htm,

together with the code used to create an interactive website where the results of our extension will be displayed.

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



