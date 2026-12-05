import { ApiError, rawRequest, toApiError } from '../api/http';
import type { Outcome } from '../domain/outcome';
import { mockupMode } from '../mockupMode';

export interface ScreeningContext {
  model: string;
  outcome: Outcome;
  oscc_probability: number;
  tau: number;
  margin: number;
}

export interface Turn {
  role: 'user' | 'assistant';
  content: string;
}

export interface DoneEvent {
  message_id: string;
  route: 'answer' | 'escalation' | 'refusal' | 'safe_redirect' | 'fallback';
  content: string;
  helplines: string[];
  links: { label: string; path: string }[];
  proposed_action: { type: string; label: string; path: string } | null;
  disclaimer: string;
}

export interface SseEvent {
  event: string;
  data: string;
}

export function parseSse(buffer: string): { events: SseEvent[]; rest: string } {
  const normalised = buffer.replace(/\r\n/g, '\n');
  const blocks = normalised.split('\n\n');
  const rest = blocks.pop() ?? '';
  const events: SseEvent[] = [];
  for (const block of blocks) {
    let event = 'message';
    const data: string[] = [];
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim();
      else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
    }
    if (data.length > 0) events.push({ event, data: data.join('\n') });
  }
  return { events, rest };
}

export async function askAssistant(
  content: string,
  history: Turn[],
  context: ScreeningContext | null,
  onDelta: (text: string) => void,
  signal?: AbortSignal,
  page?: string,
): Promise<DoneEvent> {
  if (mockupMode) {
    return {
      message_id: crypto.randomUUID(),
      route: 'fallback',
      content:
        'This mockup can open pages for you. Try asking “Open research” or “Open screening”. Live answers are available in the local research app.',
      helplines: [],
      links: [],
      proposed_action: null,
      disclaimer: '',
    };
  }
  const body: Record<string, unknown> = {
    page,
    content: content.slice(0, 2000),
    history: history.slice(-10).map((h) => ({ role: h.role, content: h.content.slice(0, 2000) })),
  };
  if (context) body.screening_context = context;
  const response = await rawRequest('/assistant/messages', {
    method: 'POST',
    body: JSON.stringify(body),
    headers: { Accept: 'text/event-stream' },
    signal: signal ?? null,
  });
  if (!response.ok) throw await toApiError(response);
  if (!response.body) throw new ApiError(response.status, null, 'Empty response');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let done: DoneEvent | null = null;
  let fallback = false;
  for (;;) {
    const chunk = await reader.read();
    if (chunk.done) break;
    buffer += decoder.decode(chunk.value, { stream: true });
    const parsed = parseSse(buffer);
    buffer = parsed.rest;
    for (const ev of parsed.events) {
      if (ev.event === 'meta')
        fallback = (JSON.parse(ev.data) as { route?: string }).route === 'fallback';
      else if (ev.event === 'delta' && !fallback)
        onDelta((JSON.parse(ev.data) as { text: string }).text);
      else if (ev.event === 'done') done = JSON.parse(ev.data) as DoneEvent;
    }
  }
  const tail = parseSse(`${buffer}\n\n`);
  for (const ev of tail.events) {
    if (ev.event === 'done') done = JSON.parse(ev.data) as DoneEvent;
  }
  if (done?.route === 'fallback')
    throw new ApiError(503, null, 'Aster is temporarily unavailable.');
  if (!done) throw new ApiError(response.status, null, 'The reply ended early');
  return done;
}
