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

function isIframe(element: Element | null): element is HTMLIFrameElement {
  return element !== null && element.tagName.toLowerCase() === 'iframe' &&
    element.namespaceURI === 'http://www.w3.org/1999/xhtml';
}

/** Mermaid obtains a fresh database for every Diagram, including retained instances. */
export function externalDiagram(kind: DiagramKind, analyse: Analyse, draw: Draw, parse?: Parse): ExternalDiagramDefinition {
  const id = `rcagent-${kind}`;
  return {
    id,
    detector: text => new RegExp(`^\\s*${kind}-beta(?:\\s|$)`).test(text),
    loader: async () => {
      interface State {
        model: DiagramModel;
        analysis: DiagramAnalysis;
        accessibilityTitle: string;
        theme: 'default' | 'dark';
        sandbox: boolean;
      }
      const states = new WeakMap<object, State>();
      let settings: Pick<State, 'theme' | 'sandbox'> = { theme: 'default', sandbox: false };
      const makeDb = () => {
        const state: State = { model: emptyModel(kind), analysis: {}, accessibilityTitle: '', ...settings };
        const db = {
          preserveCommentsWhenParsing: true,
          clear: () => { state.model = emptyModel(kind); state.analysis = {}; state.accessibilityTitle = ''; },
          getDiagramTitle: () => state.model.title,
          setDiagramTitle: (value: string) => { state.model.title = value; },
          getAccTitle: () => state.model.accessibilityTitle || state.accessibilityTitle || state.model.title || `${kind} diagram`,
          setAccTitle: (value: string) => { state.accessibilityTitle = value; },
          getAccDescription: () => state.model.description ||
            `${kind} representation of supplied assertions. Diagram structure does not establish causation or effectiveness.`,
          setAccDescription: (value: string) => { state.model.description = value; },
          validate: () => { state.analysis = analyse(state.model); },
        };
        states.set(db, state);
        return db;
      };
      const parser = {
        parser: { yy: makeDb() },
        parse: (text: string) => {
          const state = states.get(parser.parser.yy);
          if (!state) throw new Error('Missing isolated Mermaid diagram database');
          const title = state.model.title;
          const description = state.model.description;
          state.model = parse ? parse(text) : parseDiagram(text, kind);
          if (!state.model.title) state.model.title = title;
          if (!state.model.description) state.model.description = description;
          state.analysis = analyse(state.model);
          Object.assign(state, settings);
        },
      };
      return { id, diagram: {
        get db() { return makeDb(); },
        init: config => { settings = { theme: config.theme === 'dark' ? 'dark' : 'default', sandbox: config.securityLevel === 'sandbox' }; },
        parser,
        renderer: { draw: (_text, svgId, _version, diagramObject) => {
          const state = states.get(diagramObject.db);
          if (!state) throw new Error('Missing isolated Mermaid diagram database');
          const iframe = document.getElementById(`i${svgId}`);
          const sandboxDocument = isIframe(iframe) ? iframe.contentDocument : null;
          const surfaceDocument = state.sandbox && sandboxDocument ? sandboxDocument : document;
          const element = surfaceDocument.getElementById(svgId);
          if (!isSvg(element)) {
            throw new Error('Mermaid did not provide an SVG drawing surface');
          }
          draw(element, state.model, state.analysis, state.theme);
        } },
      } };
    },
  };
}

/** Register an explicit list. Existing upstream diagram registrations are untouched. */
export async function registerDiagrams(mermaid: Mermaid, definitions: ExternalDiagramDefinition[]): Promise<void> {
  await mermaid.registerExternalDiagrams(definitions);
}
