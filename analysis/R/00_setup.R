# Shared setup: packages, paths, colours, helpers.
# Run from the repository root:  Rscript analysis/R/run_all.R

pkgs <- c("readxl", "data.table", "survey", "fixest", "lme4", "ggplot2", "scales", "jsonlite")
missing <- pkgs[!vapply(pkgs, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) install.packages(missing, repos = "https://cloud.r-project.org")
suppressPackageStartupMessages({
  library(data.table); library(survey); library(fixest); library(ggplot2); library(scales)
})
options(survey.lonely.psu = "adjust", datatable.print.nrows = 50)

ROOT <- normalizePath(".")
if (!file.exists(file.path(ROOT, "data_sources.json")))
  stop("Lancer depuis la racine du dépôt (dossier contenant data_sources.json).")
RAW_XLSX <- file.path(ROOT, "analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx")
OUT <- file.path(ROOT, "analysis/output")
FIG <- file.path(OUT, "figures"); TAB <- file.path(OUT, "tables"); CACHE <- file.path(OUT, "cache")
for (d in c(FIG, TAB, CACHE)) dir.create(d, recursive = TRUE, showWarnings = FALSE)

# Colours copied from dashboard/palette.py: one neutral, others only when they encode something.
NEUTRAL <- "#12796C"; TEXT <- "#233B35"; CONNECTOR <- "#BCCAC4"
TRUE_COL <- "#12796C"; FALSE_COL <- "#B06F54"; GREY <- "#8A8F8C"

theme_arcom <- function(base = 11) {
  theme_minimal(base_size = base, base_family = "sans") +
    theme(text = element_text(colour = TEXT), plot.title = element_text(face = "bold", size = base + 2),
          plot.title.position = "plot", plot.caption.position = "plot",
          plot.caption = element_text(colour = "#5d6b66", size = base - 2, hjust = 0),
          panel.grid.minor = element_blank(), panel.grid.major.y = element_blank(),
          legend.position = "top", legend.justification = "left")
}
SOURCE_CAPTION <- "Source : ARCOM, « Les Français et les fausses informations », terrain 14–26 nov. 2025, n = 2 001, résultats pondérés (POIDS)."
save_fig <- function(p, name, w = 8, h = 5) ggsave(file.path(FIG, paste0(name, ".png")), p, width = w, height = h, dpi = 200, bg = "white")
write_tab <- function(x, name) fwrite(x, file.path(TAB, paste0(name, ".csv")), bom = TRUE)

# Markdown table writer (no extra package needed).
md_table <- function(df, digits = 3) {
  df <- as.data.frame(df)
  df[] <- lapply(df, function(x) if (is.numeric(x)) formatC(x, digits = digits, format = "f") else as.character(x))
  c(paste0("| ", paste(names(df), collapse = " | "), " |"),
    paste0("|", paste(rep("---", ncol(df)), collapse = "|"), "|"),
    apply(df, 1, function(r) paste0("| ", paste(r, collapse = " | "), " |")))
}
pct <- function(x, d = 1) formatC(100 * x, format = "f", digits = d)
