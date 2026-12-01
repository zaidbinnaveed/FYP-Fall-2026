import { Fragment, type ReactNode } from 'react';

function inline(text: string): ReactNode[] {
  return text
    .split(/(\*\*[^*]+\*\*)/g)
    .map((part, i) =>
      part.startsWith('**') && part.endsWith('**') && part.length > 4 ? (
        <strong key={i}>{part.slice(2, -2)}</strong>
      ) : (
        <Fragment key={i}>{part.replace(/\*([^*]+)\*/g, '$1')}</Fragment>
      ),
    );
}

export function RichText({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let list: string[] = [];
  const flush = (key: string) => {
    if (list.length > 0) {
      blocks.push(
        <ul key={key}>
          {list.map((item, i) => (
            <li key={i}>{inline(item)}</li>
          ))}
        </ul>,
      );
      list = [];
    }
  };
  text.split('\n').forEach((raw, i) => {
    const line = raw.trim();
    if (/^\|?\s*:?-{3,}/.test(line)) return;
    const bullet = /^([-*•]|\d+[.)])\s+(.*)$/.exec(line);
    if (bullet) {
      list.push(bullet[2] ?? '');
      return;
    }
    flush(`l${i}`);
    if (!line) return;
    if (line.startsWith('|')) {
      const cells = line
        .split('|')
        .map((c) => c.trim())
        .filter(Boolean);
      blocks.push(<p key={i}>{inline(cells.join(' — '))}</p>);
      return;
    }
    blocks.push(<p key={i}>{inline(line.replace(/^#+\s*/, ''))}</p>);
  });
  flush('end');
  return <div className="rich-text">{blocks}</div>;
}
