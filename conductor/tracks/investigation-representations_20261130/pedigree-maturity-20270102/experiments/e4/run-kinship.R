# Test-only wrapper around unmodified separately licensed kinship2 source.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 4) stop("Usage: source-directory rows.tsv twins.tsv output.csv")
source(file.path(args[1], "R", "kindepth.R"))
source(file.path(args[1], "R", "kinship.R"))
rows <- read.delim(args[2], colClasses = "character", check.names = FALSE)
if (!identical(names(rows), c("individualId", "paternalId", "maternalId", "sex"))) stop("Unexpected columns")
twins <- read.delim(args[3], colClasses = c("character", "character", "integer"))
if (nrow(twins) > 0) {
  source(file.path(args[1], "R", "pedigree.R"))
  p <- pedigree(rows$individualId, rows$paternalId, rows$maternalId,
                as.integer(rows$sex), relation = twins, missid = "0")
  phi <- kinship(p, chrtype = "autosome")
} else {
  phi <- kinship(rows$individualId, rows$paternalId, rows$maternalId, chrtype = "autosome")
}
write.table(phi, args[4], sep = ",", col.names = NA, quote = TRUE)
cat(R.version.string, "\n")
