# Original synthetic CM01.10 comparator harness. No patient fixtures are loaded.
# This invokes the installed, unchanged kinship2 public pedigree/kinship API.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
directory <- normalizePath(args[[1]], mustWork = TRUE)
stopifnot(as.character(utils::packageVersion("kinship2")) == "1.9.6.2")
loaded_path <- normalizePath(find.package("kinship2"), mustWork = TRUE)
expected_path <- file.path(directory, "engine-library", "kinship2")
if (dir.exists(expected_path)) stopifnot(identical(loaded_path, normalizePath(expected_path)))
description <- utils::packageDescription("kinship2")
utils::write.table(data.frame(field = c("Package", "Version", "Built", "LoadedPath"),
                             value = c(description$Package, description$Version,
                                       description$Built, loaded_path)),
                   file.path(directory, "engine-metadata.tsv"), row.names = FALSE,
                   quote = TRUE, sep = "\t")
index <- utils::read.delim(file.path(directory, "case-index.tsv"),
                          stringsAsFactors = FALSE, check.names = FALSE)
outcomes <- list()
for (case_id in index$case) {
  warnings <- character()
  result <- tryCatch(withCallingHandlers({
    prefix <- file.path(directory, case_id)
    people <- utils::read.delim(file.path(prefix, "people.tsv"),
                               stringsAsFactors = FALSE, check.names = FALSE,
                               colClasses = "character", na.strings = character())
    # These sex values are explicitly authored comparator-fixture inputs.
    # They are not inferred from any clinical source, display, or gender field.
    engine_sex <- people$engine_sex
    if (all(engine_sex %in% c("1", "2", "3"))) engine_sex <- as.integer(engine_sex)
    parameters <- list(id = people$id, dadid = people$paternal,
                       momid = people$maternal, sex = engine_sex,
                       missid = "")
    twins <- utils::read.delim(file.path(prefix, "twins.tsv"),
                              stringsAsFactors = FALSE, check.names = FALSE)
    if (nrow(twins) > 0L) parameters$relation <- twins
    pedigree <- do.call(kinship2::pedigree, parameters)
    observed <- kinship2::kinship(pedigree, chrtype = "autosome")
    stopifnot(identical(rownames(observed), people$id))
    stopifnot(identical(colnames(observed), people$id))
    stopifnot(all(is.finite(observed)))
    expected <- as.matrix(utils::read.csv(file.path(prefix, "expected-phi.csv"),
                                         check.names = FALSE))
    stopifnot(identical(dim(observed), dim(expected)))
    maximum_error <- max(abs(observed - expected))
    utils::write.csv(observed, file.path(prefix, "observed-phi.csv"),
                     row.names = FALSE, quote = TRUE)
    if (file.exists(file.path(prefix, "request-identity.txt"))) {
      stopifnot(file.copy(file.path(prefix, "request-identity.txt"),
                         file.path(prefix, "returned-request-identity.txt"), overwrite = FALSE))
    }
    utils::write.table(data.frame(id = people$id, F = 2 * diag(observed) - 1),
                       file.path(prefix, "observed-inbreeding.tsv"),
                       row.names = FALSE, sep = "\t", quote = FALSE)
    stopifnot(maximum_error <= 1e-12)
    stopifnot(max(abs(observed - t(observed))) <= 1e-12)
    list(case = case_id, status = "pass", maximum_absolute_error = maximum_error,
         message = "", warnings = paste(warnings, collapse = " | "))
  }, warning = function(w) {
    warnings <<- c(warnings, conditionMessage(w))
    invokeRestart("muffleWarning")
  }), error = function(e) {
    list(case = case_id, status = "fail", maximum_absolute_error = NA_real_,
         message = gsub("[\r\n\t]+", " ", conditionMessage(e)),
         warnings = paste(warnings, collapse = " | "))
  })
  outcomes[[length(outcomes) + 1L]] <- as.data.frame(result, stringsAsFactors = FALSE)
}
summary <- do.call(rbind, outcomes)
utils::write.table(summary, file.path(directory, "outcomes.tsv"), sep = "\t",
                   row.names = FALSE, quote = FALSE, na = "NA")
capture.output(utils::sessionInfo(), file = file.path(directory, "session-info.txt"))
print(summary, row.names = FALSE)
quit(status = if (all(summary$status == "pass")) 0L else 1L)
