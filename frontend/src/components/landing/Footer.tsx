import { WAITLIST_URL } from "@/lib/assets";
import { Wordmark } from "./Header";

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="footer-cloud" aria-hidden="true" />
      <div className="container footer-inner">
        <div className="footer-top">
          <div className="footer-brand">
            <a className="footer-logo" href="#top" aria-label="PRITHVIX home">
              <Wordmark />
            </a>
            <p>
              For the parts the textbook <span className="script">skips</span>.
            </p>
          </div>

          <nav className="footer-links" aria-label="Footer navigation">
            <a href="/labzones">The Lab</a>
            <a href="#built">What&apos;s built</a>
            <a href="#pricing">Pricing</a>
            <a href="#partnership">For schools</a>
            <a href="/teacher">Teacher portal</a>
            <a href="#equipment">Equipment network</a>
            <a href="/student/signup">Student portal</a>
            <a href="#faq">FAQ</a>
            <a href={WAITLIST_URL}>Join waitlist</a>
          </nav>

          <a
            className="footer-social"
            href="https://www.linkedin.com/"
            aria-label="PRITHVIX on LinkedIn"
            target="_blank"
            rel="noreferrer"
          >
            <span>in</span>
          </a>
        </div>

        <div className="footer-bottom">
          <span>© 2026 PRITHVIX. All Rights Reserved.</span>
          <span className="footer-credit">
            Crafted with <span className="script">evidence</span>
          </span>
        </div>
      </div>
    </footer>
  );
}
