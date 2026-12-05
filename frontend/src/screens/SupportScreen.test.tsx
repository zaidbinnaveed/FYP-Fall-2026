import { fireEvent, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { envelope, json, mockFetch } from '../test/fetchMock';
import { expectNoAxeViolations, renderApp } from '../test/render';

it('redirects legacy support links to Contact Us and offers email when delivery is unavailable', async () => {
  mockFetch({ '/contact/config': () => json(200, { enabled: false }) });
  renderApp('/support');
  expect(await screen.findByRole('heading', { name: 'Contact Us' })).toBeVisible();
  expect(screen.getByRole('link', { name: 'zaidbinnaveed04@gmail.com' })).toHaveAttribute(
    'href',
    'mailto:zaidbinnaveed04@gmail.com',
  );
  expect(screen.queryByRole('button', { name: 'Send inquiry' })).toBeNull();
  await expectNoAxeViolations();
});

it('keeps the message available after failure and confirms only accepted delivery', async () => {
  let accepted = false;
  mockFetch({
    '/contact/config': () => json(200, { enabled: true }),
    'POST /contact': () =>
      accepted ? json(202, { accepted: true }) : envelope(503, 'DELIVERY_FAILED'),
  });
  renderApp('/contact');
  await screen.findByRole('button', { name: 'Send inquiry' });
  fireEvent.change(screen.getByLabelText('Full name'), { target: { value: 'Test Sender' } });
  fireEvent.change(screen.getByLabelText('Email address'), {
    target: { value: 'sender@example.com' },
  });
  fireEvent.change(screen.getByLabelText('Subject'), { target: { value: 'Research question' } });
  const message = screen.getByLabelText('Message', { exact: true });
  fireEvent.change(message, { target: { value: 'Where can I read about the dataset?' } });
  fireEvent.click(screen.getByRole('button', { name: 'Send inquiry' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('could not be sent');
  expect(message).toHaveValue('Where can I read about the dataset?');
  accepted = true;
  fireEvent.click(screen.getByRole('button', { name: 'Send inquiry' }));
  expect(await screen.findByText('The mail service accepted your inquiry.')).toBeVisible();
  expect(message).toHaveValue('');
});
