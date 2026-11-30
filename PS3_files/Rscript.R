
#import libraries
library(readxl)   
library(haven)    
library(dplyr)
library(readr)
library(tidyr)
library(purrr)
library(stringr)
library(fixest)
library(data.table)
library(modelsummary)
library(tinytable)
library(tibble)
library(ggplot2)

#Use the paper's significance convention (10%/5%/1%) in all etable() outputs
setFixest_etable(signif.code = c("***" = 0.01, "**" = 0.05, "*" = 0.1))

#Reminder: Set your working directory as this file's position in your cloned repository
#(under PS3_files)

##################################################################################
#REPLICATION
#####################################################################################

#1.CLEANING WATER DATA
#Import bulk data
df_bulk <- read_csv("Data/PaperData/CSV/AQUASTAT Statistics Bulk Download (English).csv")
df_bulk <- data.frame(df_bulk)

#Rename variable m49 to "CountryCode"
df_bulk <- df_bulk %>%
  rename(CountryCode = M49)
#Rename variable Area to "CountryName"
df_bulk <- df_bulk %>%
  rename(CountryName = Country)

#Define mean_nm() function to deal with duplicated values for CountryName-Year-Variable obs
##calculatesmean values for non-NA values, returns NA_real_ otherwise (as done by authors)
mean_nm <- function(x) {
  x <- x[!is.na(x)]
  if (length(x) > 0) mean(x) else NA_real_
}

#collapse value (mean when duplicates) by CountryName, CountryCode, Variable, Unit, Year
df_bulk <- df_bulk %>%
  group_by(CountryName, CountryCode, Variable, Unit, Year) %>%
  summarise(value = mean_nm(Value), .groups = "drop") %>%
  arrange(CountryName, CountryCode, Variable, Unit, Year)

df_bulk <- data.frame(df_bulk)

#Keep only values of "Variable" needed to reproduce table 3 (and for extension)
vars_df_bulk <- c("MDG 7.5. Freshwater withdrawal as % of total renewable water resources",
                  "SDG 6.4.2. Water Stress",
                  "Total water withdrawal",
                  "Total water withdrawal per capita")
df_bulk <- df_bulk %>%
  filter(Variable %in% vars_df_bulk)

#Rename values of "Variable" following authors' labelling
vardict_df_bulk <- c(
  "MDG 7.5. Freshwater withdrawal as % of total renewable water resources" = "FreshwaterWithdrawal_rtrwr",
  "SDG 6.4.2. Water Stress" = "WaterStress",
  "Total water withdrawal" = "Total_water_withdrawal",
  "Total water withdrawal per capita" = "Total_water_withdrawal_pc"
  )
df_bulk <- df_bulk %>%
  mutate(
    Variable = recode(
      Variable,
      !!!vardict_df_bulk
    )
  )

#Transform df_bulk into wide format
df_bulk <- df_bulk %>%
  pivot_wider(
    id_cols = c(CountryName, CountryCode, Year),
    names_from = Variable,
    values_from = value
  )
df_bulk <- data.frame(df_bulk)

#Import country matching dataset
df_country <- read_dta("Data/PaperData/Stata/CountryDataMatching_vs0.dta")
df_country <- data.frame(df_country)

#Define country-name dictionary for different values of CountryName between df_country and df_bulk
country_dict <- c(
  "Antigua and Barbuda" = "Antigua And Barbuda",
  "Bolivia (Plurinational State of)" = "Bolivia",
  "Bosnia and Herzegovina" = "Bosnia",
  "Congo" = "Congo, Rep.",
  "Democratic Republic of the Congo" = "Congo, Dem. Rep.",
  "Côte d'Ivoire" = "Cote D'Ivoire",
  "Czechia" = "Czech Republic",
  "Democratic People's Republic of Korea" = "N Korea",
  "Iran (Islamic Republic of)" = "Iran",
  "Lao People's Democratic Republic" = "Lao",
  "Netherlands (Kingdom of the)" = "Netherlands",
  "Republic of Korea" = "S Korea",
  "Republic of Moldova" = "Moldova",
  "Saint Kitts and Nevis" = "St. Kitts And Nevis",
  "Saint Lucia" = "St. Lucia",
  "Saint Vincent and the Grenadines" = "St. Vincent And The Grenadines",
  "Sao Tome and Principe" = "SãO Tomé And PríNcipe",
  "Syrian Arab Republic" = "Syria",
  "Trinidad and Tobago" = "Trinidad And Tobago",
  "Türkiye" = "Turkey",
  "United Kingdom of Great Britain and Northern Ireland" = "United Kingdom",
  "United Republic of Tanzania" = "Tanzania",
  "United States of America" = "USA",
  "Venezuela (Bolivarian Republic of)" = "Venezuela",
  "Viet Nam" = "Vietnam"
)
#Apply dictionary to CountryName of df_bulk
df_bulk <- df_bulk %>%
  mutate(
    CountryName = recode(
      CountryName,
      !!!country_dict
    )
  )

#Left join of df_country to df_bulk
df_bulk <- df_bulk %>%
  left_join(df_country %>%
              select(CountryName, iso3, Reg, SubReg, WBIncome2021),
            by = "CountryName"
            )

#2.CLEANING WORLD BANK INDICATORS DATA
#Import, reshape, and merge World Bank indicators excel files
#Import only files needed for replication of Table 3
wb_file <- c(
  "GDP growth at constant local currency",
  "GDP pc PPP constant 2017 USD",
  "freshwater withdrawals as a fraction of available internal resources"
)
#local v1-v3: variable names
wb_var <- c(
  "GDP_gr",
  "GDPpcPPP2017usd",
  "Freshwater_withdrawal_rIR"
)

#Define function to import and reshape one World Bank excel file
wb_indicators <- tibble(
  file = wb_file,
  variable = wb_var
)

#Define function to import and reshape one World Bank indicator
read_wb_indicator <- function(file, variable) {
  #Import Excel workbook
  df <- readxl::read_excel(
    file.path("Data", "Paperdata", "Excel", paste0("WB ", file, ".xls")),
    sheet = "Data",
    .name_repair = "minimal"
  )
  #Standardize the first four column names
  names(df)[1:4] <- c(
    "CountryName",
    "CountryCode",
    "IndicatorName",
    "IndicatorCode"
  )
  #Save the indicator description
  indicator_label <- df$IndicatorName[1]
  
  #Rename year columns (1960–2022)
  year_cols <- 5:67
  stopifnot(ncol(df) >= max(year_cols))
  names(df)[year_cols] <- as.character(1960:2022)
  #Reshape to long format
  df_long <- df %>%
    select(-IndicatorName, -IndicatorCode) %>%
    mutate(
      across(
        all_of(as.character(1960:2022)),
        as.numeric
      )
    ) %>%
    pivot_longer(
      cols = all_of(as.character(1960:2022)),
      names_to = "Year",
      names_transform = list(Year = as.integer),
      values_to = variable
    ) %>%
    arrange(CountryName, CountryCode, Year)
  #Return data and indicator label
  list(
    data = df_long,
    label = indicator_label
  )
}

#Import all WB files
wb_results <- map2(
  wb_indicators$file,
  wb_indicators$variable,
  read_wb_indicator
)

#Extract variable labels
wb_labels <- map_chr(wb_results, "label")
names(wb_labels) <- wb_indicators$variable

#Merge all WB indicators into one panel
wb_data <- wb_results %>%
  map("data") %>%
  reduce(
    full_join,
    by = c("CountryName", "CountryCode", "Year"),
    relationship = "one-to-one"
  ) %>%
  arrange(CountryName, CountryCode, Year)

#Rename CountryCode to iso3
wb_data <- wb_data %>%
  rename(iso3 = CountryCode)

wb_data <- data.frame(wb_data)

#Select only useful variables
wb_data_var <- c(
  "CountryName", "iso3", "Year",
  "Freshwater_withdrawal_rIR",
  "GDPpcPPP2017usd", "GDP_gr"
)
wb_data <- wb_data %>%
  select(all_of(wb_data_var))

#Join wb_data with df_bulk
df_merged <- wb_data %>%
  inner_join(
    df_bulk %>%
      select(-CountryName,
             -any_of(setdiff(names(wb_data), c("iso3", "Year")))),
    by = c("iso3", "Year")
  )

#Cap water-scarcity measures at 100
#Set variable = min(100, `var') if 'var' < 100
for (var in c("Freshwater_withdrawal_rIR", "FreshwaterWithdrawal_rtrwr",
              "WaterStress")) {   # Total_freshwater_withdrawal
  df_merged[[var]] <- pmin(100, df_merged[[var]])
}

#Cap values of variables in X at 99% percentile of their distribution to mitigate
#effect of outliers, as done by authors (Winsorization).
#Note: we winsorize Total_water_withdrawal_pc twice to get same results of authors, 
#but we believe this should have been applied only once
X1 <- c("Freshwater_withdrawal_rIR", "Total_water_withdrawal_pc")

X2 <- c("FreshwaterWithdrawal_rtrwr", "Total_water_withdrawal_pc")
for (var in c(X1, X2)) {
  p99 <- quantile(df_merged[[var]], 0.99, type = 2, na.rm = TRUE, names = FALSE)
  if (!is.na(p99)) df_merged[[var]] <- pmin(p99, df_merged[[var]])
}

#Create logarithm of GDP variable
df_merged$lnGDP <- log(df_merged$GDPpcPPP2017usd)

#Create logarithm of total water withdrawal per capita
df_merged$lnTotal_water_withdrawal_pc <- log(df_merged$Total_water_withdrawal_pc)

#3.Run models to reproduce Table 3 of paper
#Model 1
model_1 <- feols(
  GDP_gr ~ Freshwater_withdrawal_rIR +
    lnTotal_water_withdrawal_pc + lnGDP |
    iso3 + Year,
  data = df_merged,
  vcov = ~ iso3
)

#Model 2
model_2 <- feols(
  GDP_gr ~ FreshwaterWithdrawal_rtrwr +
    lnTotal_water_withdrawal_pc + lnGDP |
    iso3 + Year,
  data = df_merged,
  vcov = ~ iso3
)

#Model 3
model_3 <- feols(
  GDP_gr ~ WaterStress +
    lnTotal_water_withdrawal_pc + lnGDP |
    iso3 + Year,
  data = df_merged,
  vcov = ~ iso3
)

#Display regression results
etable(model_1, model_2, model_3)

#4.Create table like the one in the paper to see in Viewer

#1.Collect models
models <- list(
  "(1)" = model_1,
  "(2)" = model_2,
  "(3)" = model_3
)

#2.Extract coefficient estimates, clustered SEs and p-values
est <- bind_rows(
  lapply(seq_along(models), function(j) {
    
    modelsummary::get_estimates(models[[j]]) %>%
      mutate(model = names(models)[j])
    
  })
)

#3.Format coefficients and standard errors
format_coef <- function(model_name, variable) {
  
  x <- est %>%
    filter(model == model_name, term == variable)
  
  if (nrow(x) == 0) {
    return(c("", ""))
  }
  
  stars <- ifelse(
    x$p.value < 0.01, "***",
    ifelse(x$p.value < 0.05, "**",
           ifelse(x$p.value < 0.10, "*", ""))
  )
  
  c(
    paste0(sprintf("%.3f", x$estimate), stars),
    paste0("(", sprintf("%.3f", x$std.error), ")")
  )
}

#4.Construct the table row by row
rows <- list()

add_row <- function(label, v1 = "", v2 = "", v3 = "") {
  rows[[length(rows) + 1]] <<- c(label, v1, v2, v3)
}

add_coefficient <- function(label, variable, models_present) {
  
  values <- lapply(seq_along(models), function(j) {
    if (j %in% models_present) {
      format_coef(names(models)[j], variable)
    } else {
      c("", "")
    }
  })
  
  add_row(
    label,
    values[[1]][1],
    values[[2]][1],
    values[[3]][1]
  )
  
  add_row(
    "",
    values[[1]][2],
    values[[2]][2],
    values[[3]][2]
  )
}

#Header
add_row("", "(1)", "(2)", "(3)")

#WATER USE
add_row("Water use")

add_coefficient(
  "   ln(Total water withdrawal per capita)",
  "lnTotal_water_withdrawal_pc",
  1:3
)

#Blank separator
add_row("")

#WATER SCARCITY
add_row("Water scarcity")

add_coefficient(
  "   Freshwater withdrawal (% of internal resources)",
  "Freshwater_withdrawal_rIR",
  1
)

add_coefficient(
  "   Freshwater withdrawal (% of renewable resources)",
  "FreshwaterWithdrawal_rtrwr",
  2
)

add_coefficient(
  "   Freshwater withdrawal (% of available freshwater)",
  "WaterStress",
  3
)

#Blank separator
add_row("")

#CONTROLS
add_row("Controls")

add_coefficient(
  "   ln(GDP PPP per capita)",
  "lnGDP",
  1:3
)

#5.Add goodness-of-fit statistics
add_row(
  "Observations",
  format(nobs(model_1), big.mark = ","),
  format(nobs(model_2), big.mark = ","),
  format(nobs(model_3), big.mark = ",")
)

add_row(
  "R-squared (total)",
  sprintf("%.3f", fitstat(model_1, "r2")$r2),
  sprintf("%.3f", fitstat(model_2, "r2")$r2),
  sprintf("%.3f", fitstat(model_3, "r2")$r2)
)

#6.Convert to a data frame
table_data <- as.data.frame(
  do.call(rbind, rows),
  stringsAsFactors = FALSE
)

names(table_data) <- c("", "(1)", "(2)", "(3)")

#7.Generate formatted table
tab <- tt(table_data) |>
  style_tt(
    i = c(2, 6, 14),
    bold = TRUE
  ) |>
  style_tt(
    j = 2:4,
    align = "c"
  ) |>
  style_tt(
    j = 1,
    align = "l"
  )
#Show table
tab

#Create figure with fitted vs actual values of real GDP growth (for 1964)
df_merged %>%
  filter(Year == 1964)

controls <- "lnTotal_water_withdrawal_pc + lnGDP"
fe       <- "iso3 + Year"

#Water scarcity variable in each model, with the panel title
scarcity <- c(
  "Freshwater_withdrawal_rIR"  = "(1) % of internal resources",
  "FreshwaterWithdrawal_rtrwr" = "(2) % of renewable resources",
  "WaterStress"                = "(3) % of available freshwater"
)
models_figure <- list(model_1, model_2, model_3)

##Residualise Y and X on controls + fixed effects
fwl_data <- function(model, xvar, label) {
  d <- df_merged[obs(model), ]   
  y_res <- resid(feols(as.formula(paste("GDP_gr ~", controls, "|", fe)),
                       data = d), na.rm = FALSE)
  x_res <- resid(feols(as.formula(paste(xvar, "~", controls, "|", fe)),
                       data = d), na.rm = FALSE)
  data.frame(x_res, y_res, model = label,
             beta = coef(model)[[xvar]],   
             se   = se(model)[[xvar]])     
}

plot_df <- do.call(rbind, Map(fwl_data, models_figure, names(scarcity), scarcity))
plot_df$model <- factor(plot_df$model, levels = scarcity)

##Check: the slope on the residuals should equal the Table 3 coefficient
for (m in levels(plot_df$model)) {
  d <- plot_df[plot_df$model == m, ]
  cat(m, ": slope on residuals =", round(coef(lm(y_res ~ x_res, d))[2], 4),
      " | Table 3 beta =", round(d$beta[1], 4), "\n")
}

#Binned scatter: average residuals within 20 bins of X
#(4,500+ raw points with growth rates from -64 to 150 would hide the line)
bins <- do.call(rbind, lapply(split(plot_df, plot_df$model), function(d) {
  breaks <- unique(quantile(d$x_res, probs = seq(0, 1, 0.05), na.rm = TRUE))
  d$bin  <- cut(d$x_res, breaks = breaks, include.lowest = TRUE)
  agg <- aggregate(cbind(x_res, y_res) ~ bin, data = d, FUN = mean)
  agg$model <- d$model[1]
  agg
}))

##Regression line with a 95% band from the clustered standard error.
##Both residuals have mean zero, so the line goes through the origin.
band <- do.call(rbind, lapply(split(plot_df, plot_df$model), function(d) {
  rng <- range(bins$x_res[bins$model == d$model[1]])
  x   <- seq(rng[1], rng[2], length.out = 100)
  lo  <- x * (d$beta[1] - 1.96 * d$se[1])
  hi  <- x * (d$beta[1] + 1.96 * d$se[1])
  data.frame(model = d$model[1], x = x, y = x * d$beta[1],
             ymin = pmin(lo, hi), ymax = pmax(lo, hi))
}))

p_fwl <- ggplot() +
  geom_hline(yintercept = 0, colour = "grey80") +
  geom_ribbon(data = band, aes(x = x, ymin = ymin, ymax = ymax),
              fill = "firebrick", alpha = 0.15) +
  geom_line(data = band, aes(x = x, y = y),
            colour = "firebrick", linewidth = 0.8) +
  geom_point(data = bins, aes(x = x_res, y = y_res), size = 1.8) +
  facet_wrap(~ model, scales = "free_x") +
  labs(x = "Freshwater withdrawal, residualised (pp)",
       y = "GDP growth, residualised (pp)") +
  theme_minimal(base_size = 11) +
  theme(panel.grid.minor = element_blank())

#Fitted vs actual values (model 1)

fit_models <- list(
  "(1) % of internal resources"   = model_1,
  "(2) % of renewable resources"  = model_2,
  "(3) % of available freshwater" = model_3
)

fit_df <- do.call(rbind, lapply(names(fit_models), function(label) {
  m <- fit_models[[label]]
  data.frame(actual = df_merged$GDP_gr[obs(m)],   # same rows as the model
             fitted = fitted(m),
             model  = label)
}))
fit_df$model <- factor(fit_df$model, levels = names(fit_models))

table(fit_df$model)

p_fit <- ggplot(fit_df, aes(x = fitted, y = actual)) +
  geom_point(alpha = 0.2, size = 0.6) +
  geom_abline(slope = 1, intercept = 0, colour = "firebrick") +  # 45° line
  facet_wrap(~ model, nrow = 1) +
  labs(x = "Fitted GDP growth (%)", y = "Actual GDP growth (%)") +
  theme_minimal(base_size = 10, base_family = "serif")

#save figure in folder figures
ggsave("figures/fitted_vs_actual.pdf", p_fit, width = 8, height = 3.2)

################################################################################################
#EXTENSION
################################################################################################

#Import PWT dataset with capital stock (PPP) and employed pop
df_pwt <- read_csv("Data/Externaldata/df_pwt.csv")

#Rename year to Year (for merging)
df_pwt <- df_pwt %>%
  rename(Year = year)

#Merge df_pwt to df_merged
df_merged <- df_merged %>%
  left_join(
    df_pwt,
    by = c("iso3", "Year"),
    relationship = "one-to-one"
  )

#Calculate log-transformed capital and labor
df_merged$lncn <- log(df_merged$cn)
df_merged$lnemp <- log(df_merged$emp)

#Import Rainfall data
rainfall_files <- list.files(file.path("Data/Externaldata/Climate/pre"),
                    pattern = "\\.per$", full.names = TRUE)

rain <- rbindlist(lapply(rainfall_files, function(f) {
  x <- fread(f, skip = 3)
  x$country <- sub(".*2025\\.(.*)\\.pre\\.per", "\\1", basename(f))
  x
}))
##set "-999" = missing
rain[ANN == -999, ANN := NA]
setorder(rain, country, YEAR)
##Set long-term reference period for SPI based on World Meteorological Organization
##Historic climatic benchmark 
ref_years <- 1961:1990

##Fit a normal distribution to the rainfall of the reference period and
##convert each year to a standard normal value: SPI = (rain - mean) / sd.
#(Assume normally distributed annual precipitation)

rain[, spi := (ANN - mean(ANN[YEAR %in% ref_years])) / sd(ANN[YEAR %in% ref_years]),
     by = country]
rain[!is.finite(spi), spi := NA]   #a few islands have the same value every year

#Create drought dummy which equals 1 when SPI falls below -1 until it is back at
#0 or above (WMO definition of drought)
find_drought <- function(spi) {
  drought <- rep(NA, length(spi))
  in_drought <- FALSE
  for (i in seq_along(spi)) {
    if (is.na(spi[i])) next
    if (spi[i] < -1) in_drought <- TRUE
    if (spi[i] >= 0) in_drought <- FALSE
    drought[i] <- as.numeric(in_drought)
  }
  drought
}

rain[, drought := find_drought(spi), by = country]

spi_data <- rain[, .(country, year = YEAR, rain_mm = ANN, spi, drought)]

#Map country names to Country names of df_merged (for countries in df_merged, where value differs)
country_dict2 <- c(
  "Antigua_and_Barbuda" = "Antigua and Barbuda",
  "Bosnia-Herzegovinia" = "Bosnia and Herzegovina",
  "Brunei" = "Brunei Darussalam",
  "Burkina_Faso" = "Burkina Faso",
  "Cape_Verde_Isl" = "Cabo Verde",
  "Central_African_Rep" = "Central African Republic",
  "Congo" = "Congo, Rep.",
  "Costa_Rica" = "Costa Rica",
  "Czech_Republic" = "Czechia",
  "DR_Congo" = "Congo, Dem. Rep.",
  "Dominican_Republic" = "Dominican Republic",
  "East_Timor" = "Timor-Leste",
  "Egypt" = "Egypt, Arab Rep.",
  "El_Salvador" = "El Salvador",
  "Equatorial_Guinea" = "Equatorial Guinea",
  "Gambia" = "Gambia, The",
  "Iran" = "Iran, Islamic Rep.",
  "Ivory_Coast" = "Cote d'Ivoire",
  "Kyrgyzstan" = "Kyrgyz Republic",
  "Laos" = "Lao PDR",
  "Macedonia" = "North Macedonia",
  "New_Zealand" = "New Zealand",
  "North_Korea" = "Korea, Dem. People's Rep.",
  "Papua_New_Guinea" = "Papua New Guinea",
  "Puerto_Rica" = "Puerto Rico",
  "Russia" = "Russian Federation",
  "Sao_Tome_+_Principe" = "Sao Tome and Principe",
  "Saudi_Arabia" = "Saudi Arabia",
  "Sierra_Leone" = "Sierra Leone",
  "Slovakia" = "Slovak Republic",
  "South_Africa" = "South Africa",
  "South_Korea" = "Korea, Rep.",
  "South_Sudan" = "South Sudan",
  "Sri_Lanka" = "Sri Lanka",
  "St_Kitts_and_Nevis" = "St. Kitts and Nevis",
  "St_Lucia" = "St. Lucia",
  "St_Vincent" = "St. Vincent and the Grenadines",
  "Swaziland" = "Eswatini",
  "Syria" = "Syrian Arab Republic",
  "Trinidad_and_Tobago" = "Trinidad and Tobago",
  "Turkey" = "Turkiye",
  "USA" = "United States",
  "United_Arab_Emirates" = "United Arab Emirates",
  "United_Kingdom" = "United Kingdom",
  "Venezuela" = "Venezuela, RB",
  "Vietnam" = "Viet Nam",
  "Yemen" = "Yemen, Rep."
)
spi_data <- spi_data %>%
  mutate(
    country = recode(
      country,
      !!!country_dict2
    )
  )

#Rename variables of spi_data for joining
spi_data <- spi_data %>%
  rename(CountryName = country)
spi_data <- spi_data %>%
  rename(Year = year)

#Merge spi_data with df_merged
df_merged <- df_merged %>%
  left_join(
    spi_data,
    by = c("CountryName", "Year")
  )

#Create log-transformed Total water withdrawal
df_merged$lnTotal_water_withdrawal <- log(df_merged$Total_water_withdrawal)

#Create log-transformed water scarcity variables
df_merged$lnFreshwater_withdrawal_rIR <- log(df_merged$Freshwater_withdrawal_rIR)
df_merged$lnFreshwaterWithdrawal_rtrwr <- log(df_merged$FreshwaterWithdrawal_rtrwr)
df_merged$lnWaterStress <- log(df_merged$WaterStress)


################# Model Specification  #########################################
#Differenced regression equation (growth-growth)

#Calculate first difference of log-transformed variables
ms3_var <- c("iso3", "Year", "lnFreshwater_withdrawal_rIR",
             "lnTotal_water_withdrawal", "lncn", "lnemp",
             "lnFreshwaterWithdrawal_rtrwr", "lnWaterStress")
df_merged_diff <- df_merged %>%
  select(all_of(ms3_var))

#Apply differencing and rename variables
df_merged_diff <- df_merged_diff %>%
  group_by(iso3) %>%
  arrange(Year, .by_group = TRUE) %>%
  mutate(across(
    -Year,
    ~ if_else(Year - lag(Year) == 1, .x - lag(.x), NA_real_)
  )) %>%
  ungroup() %>%
  rename_with(
    ~ paste0(.x, "_diff"),
    -c(iso3, Year)
  )

df_merged_diff <- data.frame(df_merged_diff)

#Calculate log-difference of GDP 
df_merged$lnGDP_diff <- log(1 + df_merged$GDP_gr/100)

#Merge df_merged to df_merged_diff
df_merged_diff <- df_merged_diff %>%
  left_join(
    df_merged,
    by = c("iso3", "Year")
  )

#Model 1
model_greq1 <- feols(
  lnGDP_diff ~ lnFreshwater_withdrawal_rIR_diff +
    lnTotal_water_withdrawal_diff + lncn_diff + lnemp_diff + drought |
    iso3 + Year,
  data = df_merged_diff,
  vcov = ~ iso3
)
# Model ext2
model_greq2 <- feols(
  lnGDP_diff ~ lnFreshwaterWithdrawal_rtrwr_diff +
    lnTotal_water_withdrawal_diff + lncn_diff + lnemp_diff + drought |
    iso3 + Year,
  data = df_merged_diff,
  vcov = ~ iso3
)

# Model ext3
model_greq3 <- feols(
  lnGDP_diff ~ lnWaterStress_diff +
    lnTotal_water_withdrawal_diff + lncn_diff + lnemp_diff + drought |
    iso3 + Year,
  data = df_merged_diff,
  vcov = ~ iso3
)
#Display regression results
etable(model_greq1, model_greq2, model_greq3)
