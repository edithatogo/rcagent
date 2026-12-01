/** Adapted from Mermaid PR #8166 at 32b3737dc59262dd166ab258c7dc8a2c28e6df4a; MIT. See ../vendor/PROVENANCE.md (or vendor/PROVENANCE.md from this directory). */
import type { CstNode, CstParser, Lexer } from 'chevrotain';

interface ChevrotainParseConfig {
  diagramType: string;
  lexer: Lexer;
  parser: CstParser;
  entry: () => CstNode;
  visit: (cst: CstNode) => void;
  /** Lines the input was shifted up by before it got here, added to the line a lexing error names. */
  lineOffset?: number;
}

/** Chevrotain marks missing locations (EOF, inserted tokens) with -1 (v13+) or NaN (older). */
export const isKnownLocation = (value: number | undefined): value is number =>
  value !== undefined && value >= 0;

/** Runs a singleton lexer/parser pair and visits the resulting CST. */
export function runChevrotainParse(config: ChevrotainParseConfig, input: string): void {
  const lexResult = config.lexer.tokenize(input);
  const lexError = lexResult.errors[0];
  if (lexError) {
    // Lexer failures never reach `parser.errors`, so callers cannot enrich them the way
    // they enrich parser errors. Attach the position here so both failure modes report
    // the same fields.
    const start = isKnownLocation(lexError.offset) ? lexError.offset : input.length;
    const end = start + (isKnownLocation(lexError.length) ? lexError.length : 0);
    throw new Error(
      `Error lexing ${config.diagramType} diagram: ${lexError.message} at line ${
        (lexError.line ?? 1) + (config.lineOffset ?? 0)
      }, column ${lexError.column ?? 1} [${start},${end})`
    );
  }

  config.parser.input = lexResult.tokens;
  const cst = config.entry();
  const parseError = config.parser.errors[0];
  if (parseError) {
    throw new Error(
      `Error parsing ${config.diagramType} diagram: ${parseError.message}`
    );
  }

  config.visit(cst);
}

