import { fireEvent, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { mapsUrl, nearbyOncologyUrl, roundCoord } from '../domain/location';
import { strings } from '../strings';
import { mockFetch } from '../test/fetchMock';
import { expectNoAxeViolations, renderApp } from '../test/render';

const t = strings.location;

function stubGeolocation(impl: (ok: PositionCallback, fail: PositionErrorCallback) => void) {
  vi.stubGlobal('isSecureContext', true);
  Object.defineProperty(window, 'isSecureContext', { value: true, configurable: true });
  Object.defineProperty(navigator, 'geolocation', {
    value: { getCurrentPosition: impl },
    configurable: true,
  });
}

describe('Find care (location and Google Maps hand-off)', () => {
  beforeEach(() => {
    mockFetch({});
  });

  it('rounds coordinates to 2 decimal places and builds the Maps search link', () => {
    expect(roundCoord(24.86079)).toBe('24.86');
    expect(roundCoord(67.00114)).toBe('67.00');
    expect(roundCoord(-24.8666)).toBe('-24.87');
    expect(nearbyOncologyUrl('24.86', '67.00')).toBe(
      'https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+24.86,67.00',
    );
    expect(mapsUrl('oncology hospital near Karachi')).toBe(
      'https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+Karachi',
    );
  });

  it('asks before locating, then shows rounded coordinates and the Maps button', async () => {
    const getCurrentPosition = vi.fn((ok: PositionCallback) =>
      ok({ coords: { latitude: 24.860794, longitude: 67.001137 } } as GeolocationPosition),
    );
    stubGeolocation(getCurrentPosition);
    renderApp('/hospitals');
    expect(getCurrentPosition).not.toHaveBeenCalled();
    expect(screen.getByText(t.consentText)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: t.useLocation }));
    expect(await screen.findByTestId('coords')).toHaveTextContent(t.coords('24.86', '67.00'));
    const link = screen.getByRole('link', { name: new RegExp(t.openMaps) });
    expect(link).toHaveAttribute(
      'href',
      'https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+24.86,67.00',
    );
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    await expectNoAxeViolations();
  });

  it('explains a denied permission and offers the city search', async () => {
    stubGeolocation((_ok, fail) => fail({ code: 1 } as GeolocationPositionError));
    renderApp('/hospitals');
    fireEvent.click(screen.getByRole('button', { name: t.useLocation }));
    expect(await screen.findByRole('alert')).toHaveTextContent(t.denied);
    expect(screen.getByLabelText(t.cityLabel)).toBeVisible();
  });

  it('opens a city search in a new tab', () => {
    const open = vi.spyOn(window, 'open').mockReturnValue(null);
    renderApp('/hospitals');
    fireEvent.change(screen.getByLabelText(t.cityLabel), { target: { value: 'Karachi' } });
    fireEvent.click(screen.getByRole('button', { name: t.citySubmit }));
    expect(open).toHaveBeenCalledWith(
      'https://www.google.com/maps/search/?api=1&query=oncology+hospital+near+Karachi',
      '_blank',
      'noopener,noreferrer',
    );
  });

  it('badges in-app ranking as FYP-II and lists no hospital records', () => {
    renderApp('/hospitals');
    expect(screen.getByRole('heading', { name: t.fyp2Heading })).toBeVisible();
    expect(screen.getByText('Coming Soon')).toBeVisible();
    expect(document.querySelector('a[href^="tel:"]')).toBeNull();
  });
});
