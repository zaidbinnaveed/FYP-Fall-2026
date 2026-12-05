import { Link } from 'react-router';
import { navItems, paths } from '../navigation';

export function SiteFooter() {
  return (
    <footer className="site-footer product-footer">
      <div className="container">
        <strong>OSCC Health Intelligence</strong>
        <p>Histopathology research, oral cancer education, and healthcare navigation.</p>
        <nav aria-label="Footer">
          {navItems
            .filter(({ path }) => path !== paths.home && path !== paths.fyp2)
            .map(({ path, label }) => (
              <Link key={path} to={path}>
                {label}
              </Link>
            ))}
          <Link to={paths.privacy}>Privacy</Link>
          <Link to={paths.terms}>Terms of Use</Link>
        </nav>
        <p>Screening results are for research and cannot establish a diagnosis.</p>
        <p>{'©'} 2026 OSCC Health Intelligence. All rights reserved.</p>
      </div>
    </footer>
  );
}
