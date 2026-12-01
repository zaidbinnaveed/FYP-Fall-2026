import { fireEvent, screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { strings } from '../strings';
import { envelope, mockFetch, sse } from '../test/fetchMock';
import { expectNoAxeViolations, renderApp } from '../test/render';
import { parseSse } from './client';

const t = strings.assistant;

const DONE = {
  message_id: 'm1',
  route: 'answer',
  intent: 'support',
  safety_flag: false,
  content: 'Hello **there**.\n- first\n- second',
  helplines: [],
  links: [],
  proposed_action: { type: 'find_hospitals', label: 'Find hospitals near you', path: '/hospitals' },
  disclaimer: strings.disclaimer,
};

function openAndAsk(text: string) {
  fireEvent.click(screen.getByRole('button', { name: t.open }));
  fireEvent.change(screen.getByLabelText(t.inputLabel), { target: { value: text } });
  fireEvent.click(screen.getByRole('button', { name: t.send }));
}

describe('assistant SSE parsing', () => {
  it('splits CRLF events and keeps an incomplete tail', () => {
    const { events, rest } = parseSse(
      'event: meta\r\ndata: {"a":1}\r\n\r\nevent: delta\r\ndata: {"text":"Hi"}\r\n\r\nevent: do',
    );
    expect(events).toEqual([
      { event: 'meta', data: '{"a":1}' },
      { event: 'delta', data: '{"text":"Hi"}' },
    ]);
    expect(rest).toBe('event: do');
  });
});

describe('floating assistant (guarded, Groq behind the API)', () => {
  it('streams a reply, renders it and offers the hospitals hand-off', async () => {
    const calls = mockFetch({
      'POST /assistant/messages': () =>
        sse([
          {
            event: 'meta',
            data: { message_id: 'm1', route: 'answer', intent: 'support', safety_flag: false },
          },
          { event: 'delta', data: { text: 'Hello **there**.\n' } },
          { event: 'delta', data: { text: '- first\n- second' } },
          { event: 'done', data: DONE },
        ]),
    });
    renderApp('/research');
    openAndAsk('What can I do here?');
    const dialog = screen.getByRole('dialog', { name: t.title });
    expect(await within(dialog).findByText('there')).toBeVisible();
    expect(within(dialog).getByText('second')).toBeVisible();
    expect(within(dialog).getByRole('button', { name: /Find hospitals near you/ })).toBeVisible();
    expect(within(dialog).getByText(new RegExp(t.imagesNever))).toBeVisible();
    const request = calls.find((c) => c.url.endsWith('/assistant/messages'));
    const body = JSON.parse(String(request?.init?.body)) as Record<string, unknown>;
    expect(body.content).toBe('What can I do here?');
    expect(body).not.toHaveProperty('image');
    await expectNoAxeViolations();
  });

  it('shows the rate-limit message from the API envelope', async () => {
    mockFetch({
      'POST /assistant/messages': () => envelope(429, 'RATE_LIMITED', { retry_after_seconds: 12 }),
    });
    renderApp('/research');
    openAndAsk('hello');
    expect(await screen.findByText(t.rateLimited(12))).toBeVisible();
  });

  it('shows helplines on the distress route when the team has configured them', async () => {
    mockFetch({
      'POST /assistant/messages': () =>
        sse([
          {
            event: 'done',
            data: {
              ...DONE,
              route: 'escalation',
              content: 'You are not alone.',
              helplines: ['Configured line'],
              proposed_action: null,
            },
          },
        ]),
    });
    renderApp('/research');
    openAndAsk('I feel hopeless');
    expect(await screen.findByText('Configured line')).toBeVisible();
    expect(screen.getByText(t.helplines)).toBeVisible();
  });

  it('closes with Escape and returns to the floating button', async () => {
    mockFetch({});
    renderApp('/research');
    fireEvent.click(screen.getByRole('button', { name: t.open }));
    fireEvent.keyDown(screen.getByRole('dialog', { name: t.title }), { key: 'Escape' });
    await waitFor(() => expect(screen.getByRole('button', { name: t.open })).toBeVisible());
  });
});
