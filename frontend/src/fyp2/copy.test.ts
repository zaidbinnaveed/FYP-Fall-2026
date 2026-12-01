import { describe, expect, it } from 'vitest';
import { fyp2Copy } from './copy';
import { formatFileSize } from './media';

describe('file size wording', () => {
  it('shows small files in KB and large files in MB', () => {
    expect(formatFileSize(300)).toBe('1 KB');
    expect(formatFileSize(512 * 1024)).toBe('512 KB');
    expect(formatFileSize(3 * 1024 * 1024)).toBe('3.0 MB');
  });
});

function allText(): string {
  const p = fyp2Copy.prescriptions;
  const r = fyp2Copy.reminders;
  return [
    JSON.stringify(fyp2Copy),
    p.pdfPreviewTitle('file.pdf'),
    r.previous('month'),
    r.next('week'),
    r.remindersCount(1),
    r.remindersCount(3),
  ].join(' ');
}

describe('FYP-II preview wording (CLAUDE.md safety rules)', () => {
  it('contains no dose amounts', () => {
    expect(allText()).not.toMatch(/\d+(\.\d+)?\s?(mg|ml|mcg|µg|g|tablets?|capsules?|drops?)\b/i);
  });

  it('never advises starting, stopping or changing medication', () => {
    expect(allText()).not.toMatch(
      /\b(stop|start|increase|decrease|reduce|double|skip) (taking|your (dose|medicine|medication))/i,
    );
  });

  it('has no placeholder text', () => {
    expect(allText()).not.toMatch(/lorem|ipsum|TODO|FIXME/i);
  });

  it('labels the badge exactly', () => {
    expect(fyp2Copy.badge).toBe('Coming in FYP-II');
  });
});
