import type { ExternalDiagramDefinition, Mermaid } from 'mermaid';
import { parseDiagram } from './parser.js';
import { emptyModel, type DiagramAnalysis, type DiagramKind, type DiagramModel } from './model.js';

export type Analyse = (model: DiagramModel) => DiagramAnalysis;
export type Draw = (svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: 'default' | 'dark') => void;
export type Parse = (text: string) => DiagramModel;

function isSvg(element: Element | null): element is SVGSVGElement {
  return element !== null && element.tagName.toLowerCase() === 'svg' &&
    element.namespaceURI === 'http://www.w3.org/2000/svg';
}

/** A fresh database is created per loader; Mermaid clears it before every parse. */
export function externalDiagram(kind: DiagramKind, analyse: Analyse, draw: Draw, parse?: Parse): ExternalDiagramDefinition {
  const id = `rcagent-${kind}`;
  return {
    id,
    detector: text => new RegExp(`^\\s*${kind}-beta(?:\\s|$)`).test(text),
    loader: async () => {
      let model = emptyModel(kind);
      let analysis: DiagramAnalysis = {};
      let accessibilityTitle = '';
      let theme: 'default' | 'dark' = 'default';
      const db = {
        preserveCommentsWhenParsing: true,
        clear: () => { model = emptyModel(kind); analysis = {}; accessibilityTitle = ''; },
        getDiagramTitle: () => model.title,
        setDiagramTitle: (value: string) => { model.title = value; },
        getAccTitle: () => model.accessibilityTitle || accessibilityTitle || model.title || `${kind} diagram`,
        setAccTitle: (value: string) => { accessibilityTitle = value; },
        getAccDescription: () => model.description ||
          `${kind} representation of supplied assertions. Diagram structure does not establish causation or effectiveness.`,
        setAccDescription: (value: string) => { model.description = value; },
        validate: () => { analysis = analyse(model); },
      };
      return { id, diagram: {
        db,
        init: config => { theme = config.theme === 'dark' ? 'dark' : 'default'; },
        parser: { parse: text => {
          const title = model.title;
          model = parse ? parse(text) : parseDiagram(text, kind);
          if (!model.title) model.title = title;
          analysis = analyse(model);
        } },
        renderer: { draw: (_text, svgId) => {
          const element = document.getElementById(svgId);
          if (!isSvg(element)) {
            throw new Error('Mermaid did not provide an SVG drawing surface');
          }
          draw(element, model, analysis, theme);
        } },
      } };
    },
  };
}

/** Register an explicit list. Existing upstream diagram registrations are untouched. */
export async function registerDiagrams(mermaid: Mermaid, definitions: ExternalDiagramDefinition[]): Promise<void> {
  await mermaid.registerExternalDiagrams(definitions);
}
