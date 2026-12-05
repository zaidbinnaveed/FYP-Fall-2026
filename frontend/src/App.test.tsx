import { screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it } from 'vitest';
import { navItems } from './navigation';
import { strings } from './strings';
import { mockFetch } from './test/fetchMock';
import { expectNoAxeViolations, renderApp } from './test/render';

describe('App shell', () => {
  beforeEach(() => {
    mockFetch({});
  });

  it('renders the landing page at /', async () => {
    renderApp('/');
    const links = await screen.findAllByRole('link', { name: /Start Image Screening/ });
    expect(links[0]).toHaveAttribute('href', '/screening');
  });

  it('offers a skip link to the main landmark on app pages', () => {
    renderApp('/research');
    expect(screen.getByRole('link', { name: strings.skipToContent })).toHaveAttribute(
      'href',
      '#main',
    );
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main');
  });

  it.each(['/login', '/screening', '/hospitals', '/support', '/admin', '/fyp2', '/no-such-page'])(
    'shows the demo-mode banner on %s',
    (path) => {
      renderApp(path);
      expect(screen.getByText(strings.demoBanner)).toBeVisible();
    },
  );

  it('lists every menu item from the navigation config', () => {
    renderApp('/research');
    const nav = screen.getByRole('navigation', { name: strings.primaryNavLabel });
    for (const item of navItems) {
      expect(within(nav).getByRole('link', { name: item.label })).toHaveAttribute(
        'href',
        item.path,
      );
    }
  });

  it('shows the floating assistant button on every page', async () => {
    renderApp('/research');
    expect(screen.getByRole('button', { name: strings.assistant.open })).toBeVisible();
    await expectNoAxeViolations();
  });

  it('redirects the retired sample routes to the screening page', async () => {
    renderApp('/upload');
    expect(
      await screen.findByRole('heading', { level: 1, name: strings.screening.heading }),
    ).toBeVisible();
  });

  it('shows a not-found page for unknown routes', async () => {
    renderApp('/no-such-page');
    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeVisible();
    await expectNoAxeViolations();
  });
});
