# PRODUCT REQUIREMENTS DOCUMENT

## ERS Subaru Jakarta Website V2

**Document version:** 1.0
**Status:** Proposed — awaiting owner approval
**Project owner:** Mas Erik Subaru Jakarta
**Dealership:** Plaza Subaru Kebon Jeruk
**Product type:** Automotive sales and information website

---

## 1. Project information

Production website:
https://ers-corp.my.id/subaru/

Sales identity:
Mas Erik Subaru Jakarta

Phone:
0895420110010

WhatsApp:
https://wa.me/62895420110010

Hosting:
Self-hosted STB HG860P.

Public connectivity:
Existing Cloudflare Tunnel.

Primary design reference:
https://www.subaru.jp/

Primary product information and temporary asset reference:
https://www.subaruindonesia.com/

This website is a personal sales consultant website, not the official Subaru Indonesia corporate website.

## 2. Product vision

Build a professional, lightweight, maintainable automotive information website inspired by Japanese automotive corporate design.

The website must prioritize authentic Subaru photography, accurate product information, clear navigation, practical purchase information, and personal trust.

The owner must be able to maintain routine website content without coding, SSH access, manual builds, or developer assistance.

## 3. Business objectives

- Generate qualified WhatsApp inquiries.
- Generate test drive requests.
- Provide accurate vehicle specifications and pricing information.
- Establish Mas Erik as a credible Subaru sales consultant.
- Support organic search visibility for relevant Subaru Jakarta searches.
- Reduce the time and technical effort required for routine content updates.
- Maintain low server resource consumption.

## 4. Target users

### Primary users

Prospective Subaru customers in Jakarta and surrounding areas.

Users researching vehicle models, prices, specifications, financing, promotions, and test drive availability.

### Administrative user

Mas Erik, a non-developer website owner who needs to update content using a simple mobile-friendly dashboard.

## 5. Product principles

1. Static-first public website.
2. Content must be separated from presentation.
3. Product information must be data-driven.
4. Authenticity over decorative marketing.
5. Mobile-first usability.
6. Minimal hosting resource requirements.
7. Simple content publishing.
8. Recoverable deployments.
9. No unnecessary infrastructure complexity.
10. Preserve existing domain and hosting arrangements.

## 6. Mandatory discovery phase

Before implementation, inspect:

- Existing source code and framework.
- Current directory structure.
- Operating system and CPU architecture.
- Available RAM and storage.
- Existing web server.
- PHP availability and compatibility.
- SQLite availability.
- Cloudflare Tunnel configuration.
- Existing domain routing.
- Other websites hosted on the same STB.
- Current backup and deployment process.
- Existing analytics and SEO configuration.
- Existing routes, content, and media assets.

Record baseline server resource usage and website performance.

Do not assume STB hardware specifications or operating system.

Do not modify unrelated services.

Do not reformat storage, reinstall the operating system, replace the web server, change tunnel credentials, or migrate the production stack without owner approval.

Produce an audit report and confirm the proposed architecture is compatible with the existing environment.

## 7. Proposed technical architecture

Use a static-first architecture.

Recommended stack, subject to discovery:

- Existing Linux operating system.
- Nginx or the existing compatible web server.
- Native PHP for administrative operations and page generation.
- SQLite for content storage.
- HTML5 and CSS3 for public pages.
- Vanilla JavaScript for limited client-side interactions.
- Cloudflare Tunnel for public access.
- Cloudflare CDN for static caching.
- Git for source version control.

Public website requests must not require database queries or PHP rendering during normal operation.

The CMS must generate static HTML from reusable templates and validated content.

Routine content updates must not require building a Node.js application.

Avoid unnecessary Docker containers, database servers, Redis, background workers, and heavyweight frameworks.

If the existing architecture already satisfies these requirements, prefer refinement over migration.

## 8. Design system

Use Subaru Japan as the primary reference for:

- Vehicle-focused information architecture.
- Automotive photography.
- Product presentation.
- Navigation structure.
- Campaign presentation.
- Editorial information hierarchy.
- Visual consistency.

Do not directly clone its source code, proprietary layout, or corporate identity.

Suggested visual direction:

- White and light grey backgrounds.
- Restrained Subaru-inspired blue accents.
- Dark charcoal text.
- Noto Sans or equivalent professional sans-serif typography.
- Structured grids.
- Small component corner radii.
- Minimal shadows.
- Clean rectangular buttons.
- Functional animations only.

Avoid generic AI-generated SaaS aesthetics, excessive cards, pills, eyebrow headings, glassmorphism, gradient backgrounds, decorative icons, and repetitive marketing sections.

Create reusable design tokens and shared components.

## 9. Information architecture

Proposed routes:

- /subaru/
- /subaru/model/
- /subaru/model/{slug}/
- /subaru/promo/
- /subaru/promo/{slug}/
- /subaru/teknologi/
- /subaru/teknologi/{slug}/
- /subaru/berita/
- /subaru/berita/{slug}/
- /subaru/tentang/
- /subaru/kontak/
- /subaru/privasi/
- /subaru/admin/

Preserve existing indexed URLs where practical.

Create redirects for legitimately replaced URLs.

All internal links, assets, canonical URLs, and generated routes must respect the /subaru/ base path.

Do not interfere with other websites on ers-corp.my.id.

## 10. Public website requirements

### FR-01 — Homepage [P0]

Provide:

- Responsive navigation.
- Configurable hero banner.
- Featured vehicle lineup.
- Active purchase promotions.
- Subaru technology overview.
- News and event preview.
- Sales consultant information.
- Contact and test drive CTA.
- Footer and disclaimer.

Hero banners must be configurable through the CMS.

Avoid displaying empty sections when relevant content is unavailable.

### FR-02 — Vehicle catalog [P0]

Display published vehicles.

Support filtering by category.

Each vehicle must contain:

- Name.
- Slug.
- Category.
- Thumbnail.
- Model year.
- Short description.
- Starting price, when verified.
- Price region.
- Availability status, when verified.
- Detail-page link.

Initial model references include Crosstrek, Forester, Outback, BRZ, WRX, and WRX Wagon.

Validate current generations and variants against Subaru Indonesia before publication.

Do not import Japan-only vehicles into the Indonesian sales catalog without verified availability.

### FR-03 — Vehicle detail pages [P0]

Provide:

- Vehicle hero image.
- Gallery.
- Overview.
- Variant selection.
- Pricing.
- Engine and performance specifications.
- Dimensions.
- Safety features.
- Interior and exterior features.
- Verified available colors.
- Brochure link.
- Model-specific WhatsApp CTA.
- Test drive inquiry.

Do not fabricate specifications, features, colors, prices, or inventory.

Features must be mapped correctly to their model and variant.

### FR-04 — Price list [P0]

Provide an easily accessible price list.

Prices must include applicable region, variant, verification date, and relevant conditions.

If price data is unavailable or unconfirmed, display an inquiry CTA instead of an invented price.

### FR-05 — Promotions [P0]

Support:

- Active and archived promotions.
- Promotional images.
- Applicable vehicles.
- Start and end dates.
- Terms and conditions.
- Promotion-specific WhatsApp CTA.

Expired promotions must not appear as active.

### FR-06 — Subaru technology [P1]

Provide educational content covering verified Subaru technologies, including EyeSight, Boxer Engine, Symmetrical AWD, and Subaru Global Platform, where applicable.

Use accurate factual descriptions and authorized visual assets.

### FR-07 — News and events [P1]

Support article listing and article detail pages.

Include publication date, title, image, summary, content, and source URL.

Do not present stock vehicle photography as actual event documentation.

### FR-08 — Sales consultant profile [P0]

Display:

- Mas Erik Subaru Jakarta.
- Plaza Subaru Kebon Jeruk.
- 0895420110010.
- Actual portrait when provided.
- Purchase consultation services.
- Test drive inquiry.
- Contact information.

Do not invent customer counts, ratings, awards, certifications, or experience.

### FR-09 — WhatsApp integration [P0]

All sales CTA links must use the centrally configured contact number.

Canonical international number:
62895420110010

Generate URL-encoded WhatsApp messages based on page context.

Example:

Halo Mas Erik, saya ingin mengetahui informasi harga dan promo Subaru Forester. Mohon informasinya. Terima kasih.

For test drive inquiries, the message may include the selected model and preferred date.

A WhatsApp inquiry must not be presented as a confirmed booking.

### FR-10 — Showroom information [P0]

Display verified dealership details.

Provide location and directions links after confirming the correct showroom address.

Do not invent operating hours.

## 11. Administrative requirements

### ADM-01 — Authentication [P0]

Secure single-owner login.

Use strong password hashing, secure sessions, CSRF protection, and rate limiting.

Support Cloudflare Access as an additional security layer when compatible.

The public website must remain accessible without authentication.

### ADM-02 — Dashboard [P0]

Display:

- Content counts.
- Active and expired promotions.
- Latest content changes.
- Last successful publish.
- Storage information.
- Backup status.
- Quick update shortcuts.

Do not display fabricated analytics.

### ADM-03 — Vehicle management [P0]

Allow the owner to create, edit, reorder, archive, and publish vehicles.

Support structured specifications, variants, prices, galleries, colors, and brochures.

No source code editing required.

### ADM-04 — Bulk price editor [P0]

Provide a single-page price editor for all published models and variants.

Support validation, verification dates, and batch saving.

### ADM-05 — Promotion management [P0]

Allow creation, editing, scheduling, publishing, and archiving of promotions.

Enforce expiration automatically.

Use Asia/Jakarta timezone.

Implement a lightweight scheduled publication task only when required.

### ADM-06 — Banner management [P0]

Allow:

- Desktop image upload.
- Mobile image upload.
- Heading and description.
- CTA label and destination.
- Display order.
- Active status.
- Optional scheduling.

### ADM-07 — Article management [P1]

Provide a simple, sanitized rich-text editor.

Support drafts, previews, publication, and source attribution.

### ADM-08 — Media management [P0]

Allow safe image and brochure uploads.

Support image optimization, metadata, alt text, and asset reuse.

Reject executable files, unsafe SVG, invalid file types, oversized uploads, and path traversal attempts.

Do not store untrusted uploads in executable directories.

Prevent deletion of assets referenced by published content unless references are resolved.

### ADM-09 — Global settings [P0]

Provide editable fields for:

- Sales name.
- WhatsApp number.
- Dealership name.
- Profile photo.
- Verified showroom information.
- Social links.
- Default SEO settings.
- Site disclaimer.
- Contact message templates.

### ADM-10 — Draft and publishing workflow [P0]

Support:

1. Edit.
2. Save draft.
3. Preview.
4. Validate.
5. Publish.
6. Refresh affected cache entries.

Use atomic file replacement or release switching.

Keep the previous successful version available.

If publication fails, retain the last valid public release and display a clear error to the administrator.

### ADM-11 — Backup and restore [P0]

Support manual backup export and scheduled backups.

Include SQLite data, media, configuration, and release metadata.

Use a consistent SQLite backup mechanism rather than unsafe live-file copying.

Maintain a configurable retention policy.

Store at least one backup copy outside the STB.

Verify restoration before production release.

## 12. Content data model

Required entities:

### SiteSettings

- Site identity
- Sales name
- Phone
- WhatsApp
- Dealership
- Showroom details
- Social links
- SEO defaults
- Disclaimer

### Vehicle

- ID
- Slug
- Name
- Category
- Model year
- Description
- Hero image
- Thumbnail
- Gallery
- Status
- Display order
- Source URL
- Last verified date

### Variant

- Vehicle ID
- Variant name
- Price in integer IDR
- Price region
- Price verification date
- Structured specifications
- Features
- Available colors
- Status

### Promotion

- ID
- Title
- Slug
- Description
- Applicable vehicles
- Image
- Start date
- End date
- Terms
- Source
- Status

### Banner

- Desktop image
- Mobile image
- Title
- Description
- CTA label
- CTA URL
- Display order
- Active status
- Schedule

### Article

- ID
- Slug
- Title
- Summary
- Body
- Cover image
- Category
- Publication date
- Source URL
- Status

### Media

- ID
- File path
- MIME type
- Dimensions
- File size
- Alt text
- Source URL
- Usage permission status

### Revision

- Entity type
- Entity ID
- Revision data
- Timestamp
- Action

All mutable entities should include appropriate creation and modification timestamps.

## 13. Asset and content sourcing

Primary reference:
https://www.subaruindonesia.com/

Use Subaru Indonesia for verified model names, product specifications, technology descriptions, available brochures, and initial photography references.

Respect copyright, trademark, website terms, and asset usage permissions.

Public availability does not automatically authorize republication.

Maintain source URLs and verification dates.

Use locally hosted, optimized copies only when permitted.

Avoid fragile third-party hotlinking.

If usage permission is unclear, use a placeholder or request authorized assets from the owner.

Do not perform unauthorized mass scraping or bypass access restrictions.

Do not copy entire articles verbatim.

Rewrite factual information in natural Indonesian while preserving accuracy.

No automatic unreviewed synchronization from Subaru Indonesia in the MVP.

## 14. Performance requirements

Target:

- Initial homepage transfer below 1.5 MB.
- Public JavaScript below 80 KB compressed.
- CSS below 50 KB compressed.
- LCP at or below 2.5 seconds.
- CLS at or below 0.1.
- INP at or below 200 milliseconds.
- Lighthouse mobile performance score of 90 or above where practical.

Use responsive images, WebP where appropriate, lazy loading below the fold, compressed assets, explicit image dimensions, and limited font families.

Do not lazy-load the primary hero image.

Generate optimized assets during upload or publication, not during every public page request.

Measure performance on the actual hosting environment.

## 15. Cloudflare requirements

Preserve the existing Cloudflare Tunnel.

Use path-scoped cache rules that do not affect unrelated websites.

Cache versioned static assets aggressively.

Use conservative HTML cache durations.

Bypass cache for admin pages, authentication, previews, and administrative APIs.

Never cache private content.

After successful publication, invalidate affected HTML URLs.

Use a least-privilege Cloudflare API token if automatic purge is implemented.

Keep credentials outside public files, Git, and client-side code.

Verify the www and non-www domain behavior before modifying redirects.

## 16. SEO and accessibility

Provide:

- Unique page titles.
- Meta descriptions.
- Canonical URLs.
- Open Graph metadata.
- XML sitemap for public content.
- Appropriate robots configuration.
- Structured data based on verified information.
- Semantic HTML.
- Accessible navigation.
- Visible focus states.
- Meaningful alternative text.
- Sufficient contrast.
- Reduced motion support.
- Correct 404 responses.

Exclude admin and preview routes from indexing.

Do not misrepresent the website as the official Subaru corporate website.

## 17. Analytics

Track, when configured and approved:

- Page views.
- Vehicle detail views.
- WhatsApp CTA clicks.
- Test drive inquiry clicks.
- Brochure downloads.
- Promotion views.

Prefer a lightweight analytics implementation.

Do not introduce a local high-volume tracking database.

Do not claim WhatsApp click events represent completed purchases or confirmed test drives.

## 18. Reliability and maintenance

Configure appropriate service recovery for the existing web server and cloudflared.

Monitor storage capacity and log growth.

Avoid unnecessary writes to flash storage.

Maintain recoverable release history.

Document restart, backup, restore, publication, and troubleshooting procedures.

The website should recover automatically after an ordinary STB reboot when the underlying services and network are healthy.

## 19. Out of scope for MVP

- Customer accounts.
- Online vehicle checkout.
- Payment gateways.
- Full CRM.
- AI chatbot.
- Automated WhatsApp broadcasting.
- Real-time dealership inventory integration.
- Automatic copying of external websites.
- Advanced credit calculation without verified financing rules.
- Multi-dealer management.
- Native mobile applications.

## 20. Acceptance criteria

The MVP is accepted when:

1. The public website is deployed under the existing /subaru/ path.
2. Vehicle information is accurate and verified.
3. All WhatsApp CTAs use the correct centrally managed number.
4. The owner can update prices from a smartphone.
5. The owner can add promotions and change banners without coding.
6. A routine content publication does not require restarting services.
7. Published pages remain available if administrative publishing fails.
8. Admin content is inaccessible to unauthorized users.
9. Expired promotions are removed from active listings.
10. Desktop and mobile layouts are consistent.
11. No broken internal links or horizontal overflow remain.
12. Backup and restoration have been successfully tested.
13. Existing unrelated services remain unaffected.
14. Performance is measured on the real hosting environment.
15. Deployment and maintenance documentation is complete.

## 21. Required project deliverables

- PRD.md
- PROJECT_PLAN.md
- AUDIT.md
- ARCHITECTURE.md
- DESIGN_SYSTEM.md
- CONTENT_SOURCES.md
- DEPLOYMENT.md
- ADMIN_GUIDE.md
- TEST_REPORT.md
- CHANGELOG.md
- Source code
- Database schema and migrations
- Safe publishing scripts
- Backup and restoration scripts
- Before-and-after screenshots where possible

## 22. Implementation rules for the coding agent

Treat this PRD as the source of truth.

Complete discovery before making infrastructure changes.

Work in isolated development or staging directories.

Do not overwrite production files during development.

Do not change existing sales identity or WhatsApp number.

Do not invent missing product or business information.

Document assumptions and unresolved issues.

Implement features incrementally.

Test each milestone before proceeding.

Maintain a rollback path.

Obtain owner approval before production cutover, destructive changes, or major technology migrations.

The final product must be professional, authentic, lightweight, secure, and maintainable by a non-developer owner.
