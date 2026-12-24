[12/24/26 12:44 AM] H.M: Writing
DIGITAL BUSINESS MANAGEMENT SYSTEM (DBMS)
AI Coding Agent Development Guidelines
Document Type: Software Engineering and Coding Standards
Project: Digital Business Management System
Architecture: Multi-Tenant, Multi-Vendor Marketplace
Backend: Django + Django REST Framework
Frontend: React + TypeScript + Vite
Database: PostgreSQL
1. GENERAL DEVELOPMENT PRINCIPLES
All AI coding agents working on this project must follow these principles.
Always generate clean, maintainable, secure, and production-ready code.
Follow industry-standard software engineering practices.
Follow SOLID, DRY, KISS, and Separation of Concerns.
Prefer simplicity over unnecessary complexity.
Build reusable, generic, and composable components.
Use meaningful names for variables, functions, classes, services, and components.
Keep business logic separate from presentation logic.
Avoid duplicate implementations.
Before creating new functionality, inspect the existing codebase and reuse existing components, services, utilities, and validators.
Never make architectural changes without considering their impact on existing modules.
Never break existing working functionality when implementing new features.
Do not generate placeholder implementations when complete functionality is required.
Do not leave unfinished TODO comments instead of implementing requested functionality.
Important: Always understand the existing project structure before generating or modifying code. Do not assume that a file, component, service, or model does not exist without checking.
2. PROJECT ARCHITECTURE
The Digital Business Management System is a centralized digital ecosystem that connects multiple independent businesses with customers through one online marketplace.
It must support multiple businesses, each operating independently while sharing the same central platform.
The system must have three distinct application interfaces.
2.1 Platform Administrator Application
The Platform Administrator manages the entire ecosystem.
Responsibilities include:
Manage platform users.
Approve and reject business registrations.
Verify businesses.
Suspend and reactivate businesses.
Manage business categories.
Manage platform-wide products and marketplace policies.
Monitor transactions.
Manage platform commissions.
Manage subscriptions and plans.
Monitor platform revenue.
Manage complaints and disputes.
Manage refund disputes.
Monitor payment transactions.
Manage platform notifications.
Generate platform-wide reports.
Manage system settings.
Manage roles and permissions.
Monitor system activities and audit logs.
2.2 Business Owner Application
Each registered business must have its own private dashboard.
Business owners must only access information belonging to their authorized business tenants.
Responsibilities include:
Business registration and profile management.
Business verification information.
Product management.
Product categories.
Product images and galleries.
Product variations and attributes.
Pricing and discounts.
Inventory management.
Stock adjustments.
Order management.
Sales management.
Point of Sale (POS).
Customer management.
Supplier management.
Purchase management.
Expense management.
Employee management.
Branch management.
Business reports.
Revenue tracking.
Financial summaries.
Promotions and coupons.
Return and refund management.
Delivery management.
Business notifications.
Business settings.
2.3 Customer Application
Customers must have access to the public marketplace.
Responsibilities include:
Browse products without necessarily creating an account.
Register and log in.
Sign in using Google.
Search for products.
Search for businesses.
Browse product categories.
Compare products and prices.
View product details.
View business information.
Add products to shopping cart.
Save favorite products.
[12/24/26 12:44 AM] H.M: Manage shopping addresses.
Place orders.
Select delivery methods.
Make payments.
View order history.
Track orders.
Request returns and refunds.
Submit product reviews.
Rate businesses.
Submit complaints.
Receive notifications.
Manage customer profiles.
Critical architectural requirement: These three applications must have distinct navigation structures, permissions, workflows, and user experiences. They must not be combined into one generic dashboard.
3. MULTI-TENANT ARCHITECTURE
The system must implement a proper multi-tenant architecture.
A tenant represents an independent business operating within the centralized marketplace.
3.1 Tenant Isolation
Each business must have its own tenant identity.
Every tenant-specific database record must be associated with the appropriate business or tenant.
Business owners must never access another business's private records.
Employees must only access information belonging to their assigned tenant and authorized branches.
Customers must only access their own private information, orders, addresses, and payment-related records.
Platform administrators must have separately controlled platform-wide permissions.
3.2 Tenant Data Protection
Implement tenant isolation at multiple levels:
Database relationships and constraints.
Backend query filtering.
Service-layer authorization.
API permission checks.
Object-level authorization.
Frontend permission-based navigation.
Never depend on frontend filtering to protect tenant information.
Never trust a tenant ID supplied by the frontend without verifying that the authenticated user has access to that tenant.
Tenant context must be established from authenticated membership and validated permissions.
Every tenant-specific service and repository must enforce the correct tenant context.
3.3 Tenant Architecture
Use a shared PostgreSQL database with tenant identification and strict tenant-scoped queries as the initial architecture.
Design the system so that future database-per-tenant or schema-per-tenant migration remains possible if business growth requires it.
Use database constraints and transactions to prevent cross-tenant data corruption.
4. AUTHENTICATION AND AUTHORIZATION
Security and access control must be centralized.
Use:
JWT Access Tokens.
JWT Refresh Tokens.
HttpOnly Cookies.
Secure password hashing.
Permission-Based Access Control.
Tenant-aware authorization.
Object-level permissions.
4.1 Authentication Methods
Support:
Email and password.
Google Sign-In.
Secure logout.
Session expiration.
Account recovery.
Password reset.
Email verification.
Account activation and suspension.
Google authentication must use a properly configured OAuth 2.0 / OpenID Connect integration.
Never trust user information supplied directly by the browser without validating the Google identity token on the backend.
4.2 JWT Configuration
Access Token
Expiration: 15 minutes.
Stored in an HttpOnly cookie.
Used for authenticated API requests.
Validate signature, issuer, audience, token type, and expiration.
Refresh Token
Expiration: 30 days.
Stored in an HttpOnly cookie.
Persist its hashed identifier or secure token representation in the database.
Rotate refresh tokens when they are used.
Detect revoked and reused refresh tokens.
Support session revocation.
Never return JWT tokens inside JSON responses.
4.3 Cookie Security
Use:
HttpOnly = true.
Secure = true in production.
SameSite = Lax or an appropriately configured stricter policy.
Appropriate cookie Path.
Environment-specific cookie settings.
Never store JWT tokens in:
localStorage.
sessionStorage.
JavaScript-accessible persistent storage.
The frontend must send cookies with authenticated requests using credentials.
4.4 Automatic Token Renewal
The frontend must not manually manage access or refresh tokens.
Implement automatic access-token renewal through a centralized backend authentication mechanism.
[12/24/26 12:44 AM] H.M: Requirements:
Validate the access token.
If valid, authenticate the request.
If expired, validate the refresh token.
Verify its database state.
Rotate the refresh token securely.
Issue new cookies.
Authenticate the user.
Continue the original request where appropriate.
Return 401 if the session is invalid.
There must be no frontend-managed refresh workflow.
The implementation must handle concurrent requests safely. Use atomic database operations, token-family tracking, or an equivalent concurrency-safe approach to prevent legitimate parallel requests from accidentally invalidating the user's session.
Do not rotate tokens on every ordinary request.
If the middleware-based approach creates reliability or security problems in the selected Django architecture, implement the equivalent centralized backend mechanism using the most secure and maintainable approach.
4.5 CSRF Protection
Because authentication uses cookies, protect state-changing requests against Cross-Site Request Forgery.
Configure:
Django CSRF protection.
Trusted origins.
Secure cookie settings.
Appropriate CORS policies.
CSRF token handling for unsafe HTTP methods.
HttpOnly cookies alone do not prevent CSRF.
4.6 Password Security
Use Django's secure password hashing facilities with Argon2 or another approved strong password hasher.
Never store plaintext passwords.
Enforce appropriate password strength.
Rate-limit login attempts.
Prevent brute-force attacks.
Support secure password reset.
Never expose password hashes through API responses.
5. PERMISSION-BASED ACCESS CONTROL (PBAC)
The entire application must be permission-based.
Roles must only serve as collections of permissions.
Do not hardcode role-based access checks inside business logic, API views, services, or React components.
5.1 Authorization Principles
The backend is the final authority.
Every protected endpoint must enforce permissions.
Every protected frontend route must check permissions.
Every action button must check permissions.
Every navigation item must check permissions.
Tenant ownership must also be verified.
Object-level access must be enforced.
The frontend must never be trusted as the only authorization mechanism.
5.2 User Types and Role Groups
The system should support the following role groups:
Platform-level roles:
Platform Super Administrator.
Platform Administrator.
Platform Support Staff.
Platform Finance Staff.
Business-level roles:
Business Owner.
Business Manager.
Inventory Manager.
Sales Manager.
Finance Manager.
Cashier.
Delivery Manager.
Employee.
Customer-level roles:
Customer.
Guest.
These roles must be configurable through the permission management system.
The same user may have different memberships and permissions in different business tenants.
A user may also own or manage multiple businesses.
5.3 Permission Naming Convention
Use the format:
resource.action
Examples:
Platform:
platform.dashboard.view
platform.users.view
platform.users.manage
platform.businesses.approve
platform.businesses.suspend
platform.transactions.view
platform.commissions.manage
platform.disputes.manage
platform.settings.manage
Business:
business.dashboard.view
business.profile.view
business.profile.update
products.view
products.create
products.update
products.delete
products.publish
inventory.view
inventory.manage
inventory.adjust
orders.view
orders.manage
sales.view
sales.create
pos.access
expenses.view
expenses.create
expenses.update
employees.view
employees.create
employees.update
employees.delete
suppliers.manage
branches.manage
reports.view
reports.export
customers.view
promotions.manage
refunds.manage
Customer:
marketplace.browse
products.view
cart.manage
orders.create
orders.view_own
orders.track_own
reviews.create
favorites.manage
complaints.create
profile.manage
5.4 Permission Database
Use database models such as:
[12/24/26 12:44 AM] H.M: User
Role
Permission
UserRole
RolePermission
UserPermission
Business
BusinessMembership
BusinessInvitation
Support:
Multiple roles per user.
Multiple permissions per role.
Direct user permissions when necessary.
Tenant-specific role assignments.
Platform-level permissions.
Permission revocation.
Permission updates without requiring code changes.
A user's effective permissions must be calculated from their authorized role assignments and direct permissions, subject to explicit restrictions and account status.
5.5 Backend Permission Enforcement
Use reusable Django REST Framework permission classes and centralized authorization services.
Example:
@require_permissions("products.create")
The implementation may use custom DRF permission classes rather than literal decorators where that better fits the framework.
Avoid:
if user.role == "Business Owner":
...
Prefer:
if user.has_permission("products.create"):
...
Always check tenant membership and object ownership in addition to the permission.
5.6 Frontend Permission Enforcement
Create a centralized permission service.
Example:
can("products.create");
can("orders.view");
can("employees.manage");
Use this service for:
Protected routes.
Sidebar navigation.
Dashboard widgets.
Action buttons.
Forms.
Tables.
Modals.
Page-level access.
Hide unauthorized actions from the interface and display a proper access-denied page when necessary.
Never treat hidden UI elements as backend security.
6. TECHNOLOGY STACK
Use the following technologies unless a documented architectural reason requires a change.
6.1 Backend
Python 3.12+.
Django.
Django REST Framework.
PostgreSQL.
Redis.
Celery.
Django Filter.
JWT authentication.
Django ORM.
6.2 Frontend
React.
TypeScript.
Vite.
Tailwind CSS.
Redux Toolkit.
RTK Query.
React Hook Form.
Zod.
React Router.
React Icons.
Use React Icons consistently. Do not introduce multiple competing icon libraries.
6.3 Infrastructure
Use where appropriate:
Docker.
Docker Compose.
Nginx.
Redis.
Celery workers.
Celery Beat.
Cloud or compatible object storage for uploaded media.
Automated deployment pipelines.
Keep infrastructure configuration separate from application business logic.
7. BACKEND ARCHITECTURE
Follow Clean Architecture and feature-based modular organization.
Recommended structure:
backend/
│
├── apps/
│ ├── authentication/
│ ├── users/
│ ├── permissions/
│ ├── businesses/
│ ├── tenants/
│ ├── marketplace/
│ ├── products/
│ ├── categories/
│ ├── inventory/
│ ├── cart/
│ ├── orders/
│ ├── payments/
│ ├── deliveries/
│ ├── pos/
│ ├── sales/
│ ├── expenses/
│ ├── suppliers/
│ ├── purchases/
│ ├── employees/
│ ├── branches/
│ ├── customers/
│ ├── reviews/
│ ├── complaints/
│ ├── refunds/
│ ├── commissions/
│ ├── subscriptions/
│ ├── notifications/
│ ├── reports/
│ └── audit_logs/
│
├── common/
│ ├── exceptions/
│ ├── pagination/
│ ├── permissions/
│ ├── validators/
│ └── utilities/
│
├── config/
├── tests/
├── manage.py
└── requirements/
7.1 Layered Architecture
Follow:
API Views / Controllers → Services → Repositories / Data Access → Models.
Views must:
Receive requests.
Validate request data.
Enforce permissions.
Call services.
Return appropriate responses.
Services must contain business logic.
Repositories or dedicated data-access modules must handle complex database access where appropriate.
Models must define fields, relationships, constraints, and small helper methods.
Serializers must validate and serialize data without becoming containers for complex business logic.
7.2 Database Design
Use PostgreSQL.
Always:
Define appropriate foreign keys.
Add indexes to frequently queried fields.
Use database constraints.
Use transactions for critical operations.
Prevent duplicate records.
Prevent invalid financial calculations.
[12/24/26 12:44 AM] H.M: Prevent cross-tenant data access.
Optimize database queries.
Avoid N+1 query problems.
Use:
select_related()
prefetch_related()
where appropriate.
Always paginate list endpoints.
Support filtering, searching, and ordering.
8. BUSINESS FUNCTIONALITY REQUIREMENTS
8.1 Business Registration and Verification
Implement a complete business registration workflow.
Include:
Business information.
Owner information.
Business category.
Contact information.
Business address.
Verification documents where required.
Application submission.
Administrator review.
Approval and rejection.
Verification status.
Suspension and reactivation.
Only approved businesses should be allowed to publish products and sell through the marketplace, subject to platform policy.
8.2 Product Management
Products must support:
Product name.
Description.
Category.
Images.
Product attributes.
Variations.
SKU.
Price.
Discounted price.
Stock quantity.
Availability status.
Business ownership.
Branch-level stock where applicable.
Publication status.
Products must always belong to a valid business tenant.
8.3 Inventory Management
Implement:
Stock tracking.
Stock adjustments.
Stock movement history.
Low-stock notifications.
Stock reservations.
Inventory transfers.
Branch-level inventory.
Inventory reports.
Prevent overselling using database transactions and appropriate concurrency controls.
Inventory must remain synchronized between the marketplace, POS, and business dashboard.
8.4 Shopping Cart and Checkout
Support:
Multiple products.
Multiple businesses.
Product quantity changes.
Stock validation.
Price validation.
Discount calculations.
Shipping calculations.
Tax calculations where applicable.
Order summaries.
For multi-vendor checkout, create a parent customer checkout/order and separate business-specific orders where necessary.
Each business must only manage its own sub-orders.
8.5 Order Management
Implement an appropriate order lifecycle:
Pending payment.
Payment processing.
Paid.
Confirmed.
Processing.
Ready for delivery or pickup.
Shipped.
Delivered.
Completed.
Cancelled.
Return requested.
Refunded.
Use validated state transitions.
Customers must only see and manage their own orders.
Business owners must only see orders belonging to their businesses.
8.6 Payment Integration
Design a provider-independent payment architecture.
Support integration with locally available and legally authorized payment providers in the target market.
The system must support:
Payment initiation.
Payment verification.
Payment confirmation.
Payment failure.
Transaction history.
Refund processing.
Payment reconciliation.
Webhook processing.
Important security requirements:
Verify payment provider callbacks and webhook signatures.
Never trust frontend payment-success messages.
Use idempotency to prevent duplicate payments.
Store transaction references.
Never store card security codes or sensitive payment credentials.
Never mark an order paid without verified payment confirmation.
Payment providers must be configurable through environment variables and secure settings.
Do not hardcode provider credentials.
8.7 Delivery Management
Support:
Business-managed delivery.
Third-party delivery integration.
Customer pickup.
Delivery address management.
Delivery fees.
Delivery status.
Tracking information.
Delivery assignment.
Delivery confirmation.
Design delivery functionality so additional providers can be integrated later.
8.8 Returns and Refunds
Support:
Customer return requests.
Return reasons.
Supporting images where appropriate.
Business review.
Return approval or rejection.
Refund requests.
Refund status.
Administrator dispute intervention.
Refunds must follow verified payment records and configured business policies.
8.9 Point of Sale (POS)
Provide a business-facing POS system.
Include:
Product selection.
[12/24/26 12:44 AM] H.M: Barcode/SKU lookup where supported.
Cart management.
Quantity adjustment.
Discounts.
Tax calculations.
Payment recording.
Receipt generation.
Cash and supported payment methods.
Sales history.
Cashier identification.
Inventory synchronization.
POS transactions must update the same inventory and financial records used by the online marketplace.
8.10 Financial Management
Support:
Sales records.
Business expenses.
Purchases.
Revenue summaries.
Profit and loss reports.
Payment records.
Refund records.
Commission calculations.
Business financial summaries.
Use accurate decimal-based monetary calculations, never floating-point arithmetic for financial values.
Store currency information with transactions.
8.11 Employee Management
Support:
Employee registration.
Employee profiles.
Business membership.
Branch assignment.
Role assignment.
Permission assignment.
Account activation and suspension.
Activity tracking.
Employees must never gain permissions outside their authorized business membership.
8.12 Supplier and Purchase Management
Support:
Supplier registration.
Supplier information.
Purchase orders.
Purchased products.
Purchase history.
Supplier payments.
Received quantities.
Inventory updates.
8.13 Reports and Analytics
Create separate analytics for:
Platform administrators:
Total businesses.
Active businesses.
Customer registrations.
Marketplace orders.
Transaction volume.
Platform commissions.
Payment summaries.
Complaints and disputes.
Business owners:
Sales.
Revenue.
Expenses.
Profit and loss.
Inventory.
Top-selling products.
Customer activity.
Order performance.
Branch performance.
Customers:
Order history.
Spending summaries where appropriate.
Saved products.
All reports must enforce permissions and tenant isolation.
9. FRONTEND ARCHITECTURE
Build the frontend using React, TypeScript, and Vite.
Recommended structure:
frontend/
│
├── src/
│ ├── app/
│ │ ├── store/
│ │ ├── router/
│ │ └── providers/
│ │
│ ├── features/
│ │ ├── authentication/
│ │ ├── marketplace/
│ │ ├── products/
│ │ ├── cart/
│ │ ├── orders/
│ │ ├── payments/
│ │ ├── businesses/
│ │ ├── inventory/
│ │ ├── pos/
│ │ ├── employees/
│ │ ├── finance/
│ │ ├── reports/
│ │ ├── permissions/
│ │ └── notifications/
│ │
│ ├── layouts/
│ │ ├── admin/
│ │ ├── business/
│ │ └── customer/
│ │
│ ├── components/
│ │ ├── common/
│ │ ├── forms/
│ │ ├── tables/
│ │ ├── dialogs/
│ │ └── navigation/
│ │
│ ├── hooks/
│ ├── services/
│ ├── utils/
│ ├── types/
│ ├── schemas/
│ ├── styles/
│ └── main.tsx
│
└── package.json
9.1 Separate Application Layouts
Create three independent layouts:
Platform Administrator Layout.
Business Owner Layout.
Customer Marketplace Layout.
Each layout must have its own navigation, sidebar or header, dashboard, routes, and workflows.
Reuse shared components when appropriate without combining unrelated role-specific functionality.
9.2 State Management
Use Redux Toolkit for shared application state and RTK Query for API communication.
Use RTK Query for:
API requests.
Caching.
Cache invalidation.
Loading states.
Error handling.
Data synchronization.
Do not duplicate API-fetching logic across components.
Use appropriate state ownership for customer carts, authentication profile data, permissions, and other shared information.
Never store JWT tokens in Redux or browser storage.
9.3 Forms and Validation
Use React Hook Form and Zod.
Every form must have:
Appropriate validation.
Clear labels.
Helpful error messages.
Loading states.
Success feedback.
Error feedback.
Disabled states when necessary.
The backend must independently validate every submitted value.
10. UI AND DESIGN SYSTEM
The application must have a modern, professional, attractive, and consistent design.
[12/24/26 12:44 AM] H.M: 10.1 Color System
The primary brand color must be blue.
Use a blue-and-white visual identity.
Create centralized semantic design tokens:
primary
primary-foreground
secondary
secondary-foreground
accent
accent-foreground
background
foreground
card
card-foreground
muted
muted-foreground
border
input
ring
success
warning
error
info
destructive
Do not hardcode individual color definitions across components.
Use centralized CSS variables or Tailwind theme configuration.
10.2 Design Requirements
Use:
Professional typography.
Consistent spacing.
Consistent border radius.
Subtle shadows.
Clear visual hierarchy.
Attractive dashboard cards.
Well-designed tables.
Appropriate empty states.
Loading skeletons.
Confirmation dialogs.
Notification messages.
Consistent iconography.
Use React Icons only.
Icons must have clear meanings and appropriate accessibility labels.
10.3 Light and Dark Themes
Support:
Light mode.
Dark mode.
Both themes must use centralized semantic design tokens.
10.4 Responsive Design
Follow a mobile-first development approach.
Support:
Device
Width
Mobile
320px–639px
Small tablet
640px–767px
Tablet
768px–1023px
Laptop
1024px–1279px
Desktop
1280px+
Large desktop
1536px+
Requirements:
Responsive navigation.
Mobile drawer menus.
Flexible layouts.
Responsive dashboard cards.
Responsive product grids.
Mobile-friendly forms.
Responsive tables.
Touch-friendly controls.
Appropriate image aspect ratios.
No horizontal overflow.
All interfaces must be tested on mobile, tablet, and desktop.
11. TYPESCRIPT STANDARDS
Use TypeScript throughout the frontend.
Never use the any type.
Enable strict TypeScript mode.
Prefer interfaces, types, and generics.
Avoid unnecessary type assertions.
Define API request and response types.
Define reusable domain types.
Properly type component props.
Properly type Redux state and RTK Query endpoints.
Avoid implicit any and unsafe type conversions.
12. API DEVELOPMENT STANDARDS
Use RESTful APIs.
Use appropriate HTTP methods:
GET
POST
PUT
PATCH
DELETE
Version APIs appropriately, for example:
/api/v1/
Use consistent response formats.
Success:
{
"success": true,
"message": "Product created successfully.",
"data": {}
}
Error:
{
"success": false,
"message": "Validation failed.",
"errors": {}
}
Use appropriate HTTP status codes:
200: Successful request.
201: Resource created.
204: Successful request without response content.
400: Invalid request.
401: Authentication required.
403: Permission denied.
404: Resource not found.
409: Resource conflict.
422: Validation error where appropriate.
500: Internal server error.
Always implement pagination for large collections.
Never expose sensitive information in API responses.
13. SECURITY STANDARDS
Implement protection against:
SQL Injection.
Cross-Site Scripting (XSS).
Cross-Site Request Forgery (CSRF).
Server-Side Request Forgery (SSRF).
Command Injection.
Path Traversal.
Unauthorized file uploads.
Brute-force attacks.
Broken access control.
Cross-tenant data leakage.
Payment manipulation.
Replay attacks.
Session hijacking.
Additional requirements:
Validate all incoming data.
Restrict file upload types and sizes.
Use secure file names.
Validate uploaded file MIME types.
Use HTTPS in production.
Apply rate limits.
Keep secrets in environment variables.
Log security events.
Never expose stack traces to customers.
Never log passwords, tokens, or payment secrets.
14. PAYMENT AND FINANCIAL DATA INTEGRITY
Financial operations must be implemented with particular care.
Use database transactions for critical operations.
Use Decimal-based monetary calculations.
Prevent duplicate payment processing.
Maintain transaction references.
Maintain payment status history.
Record commission calculations.
Keep refund records.
Verify payment provider callbacks.
Ensure order and payment status consistency.
[12/24/26 12:44 AM] H.M: Maintain audit trails for financial changes.
Never allow a customer or business owner to manipulate payment status through frontend requests.
15. FILE AND MEDIA MANAGEMENT
Support uploads for:
Business logos.
Business verification documents.
Product images.
Customer profile pictures.
Product review images.
Complaint attachments.
Other authorized business documents.
Requirements:
Validate file extensions.
Validate MIME types.
Enforce file-size limits.
Generate secure filenames.
Use Django storage.
Support appropriate cloud object storage.
Avoid storing large media files directly in PostgreSQL.
Protect private documents against unauthorized access.
16. TESTING REQUIREMENTS
Follow Test-Driven Development whenever practical.
Every feature must include appropriate tests.
Backend:
Model tests.
Service tests.
Serializer tests.
Permission tests.
Authentication tests.
API tests.
Tenant-isolation tests.
Payment tests.
Business-rule tests.
Frontend:
Component tests.
Form validation tests.
Route protection tests.
Permission visibility tests.
API integration tests.
User interaction tests.
Critical security tests must verify:
A business cannot access another business's data.
An employee cannot exceed assigned permissions.
A customer cannot access another customer's orders.
A payment cannot be marked successful without verification.
Unauthorized users cannot perform protected operations.
Do not consider a feature complete while its critical tests are failing.
17. PERFORMANCE AND SCALABILITY
The system must be designed to accommodate increasing numbers of businesses, products, customers, and transactions.
Requirements:
Optimize database queries.
Use pagination.
Use caching appropriately.
Use Redis where appropriate.
Use Celery for suitable background tasks.
Optimize images.
Use lazy loading.
Avoid unnecessary API requests.
Avoid unnecessary React re-renders.
Use appropriate database indexes.
Optimize large reports.
Avoid loading unnecessary information.
Use background processing for suitable operations such as email notifications, report generation, and other time-consuming tasks.
Do not introduce caching that could leak tenant-specific information between users.
18. NOTIFICATIONS AND BACKGROUND TASKS
Implement a centralized notification system.
Support notifications for:
New orders.
Order status changes.
Payment confirmation.
Payment failure.
Low inventory.
Business approval.
Business rejection.
New customer complaints.
Return requests.
Refund status.
Employee invitations.
Important platform announcements.
Support appropriate notification channels:
In-app notifications.
Email notifications.
SMS integration where available.
Future push notifications.
Use Celery and Redis for appropriate background processing.
19. AUDIT LOGGING
Maintain audit records for important activities.
Record:
User identity.
Business or tenant context.
Action performed.
Resource affected.
Timestamp.
Relevant event metadata.
Outcome.
Important activities include:
Login and logout.
Failed authentication.
Permission changes.
Business verification.
Product modifications.
Inventory adjustments.
Order updates.
Payment changes.
Refund decisions.
Employee management.
Financial operations.
Never record passwords, raw authentication tokens, or sensitive payment information.
Protect audit records from unauthorized modification.
20. ERROR HANDLING
Implement centralized error handling.
Requirements:
Consistent API error responses.
User-friendly frontend messages.
Appropriate HTTP status codes.
Server-side logging.
Proper validation errors.
Safe handling of unexpected exceptions.
Never expose internal stack traces, database credentials, or sensitive system information to end users.
21. ENVIRONMENT CONFIGURATION
Never hardcode:
Database credentials.
API URLs.
JWT secrets.
Google OAuth credentials.
[12/24/26 12:44 AM] H.M: Payment provider credentials.
Email credentials.
Storage credentials.
Environment-specific settings.
Use environment variables.
Provide:
Backend .env.example.
Frontend .env.example.
Development configuration.
Production configuration.
Never commit actual .env files or secrets to Git.
22. CODE QUALITY AND FILE ORGANIZATION
Recommended limits:
Code element
Guideline
Source file
300 lines
Function
40 lines
Class
200 lines
These are maintainability guidelines, not absolute limits. Do not split code into meaningless fragments simply to satisfy line counts.
Use:
ESLint.
Prettier.
Python formatting and linting tools.
Meaningful variable names.
Small functions.
Reusable components.
Clear documentation.
Remove unused imports, dead code, duplicate implementations, and unnecessary dependencies.
23. GIT AND VERSION CONTROL
Use Git throughout development.
Follow Conventional Commits.
Examples:
feat: add business registration
feat: implement product management
feat: add customer shopping cart
fix: prevent cross-tenant order access
fix: resolve inventory synchronization
refactor: improve authentication services
test: add payment integration tests
docs: update API documentation
Make small, focused commits.
Never commit:
Secrets.
Environment files.
Unnecessary generated files.
Sensitive customer information.
Private payment information.
24. DOCUMENTATION
Maintain:
Main README.
Backend README.
Frontend README.
Installation instructions.
Environment configuration guide.
Database documentation.
API documentation.
Authentication documentation.
Permission documentation.
Tenant architecture documentation.
Deployment documentation.
Use Swagger/OpenAPI or an equivalent API documentation approach.
Keep documentation synchronized with implementation.
25. AI CODING AGENT WORKFLOW
All AI coding agents must follow this workflow before implementing any feature.
Step 1: Understand the Existing Project
Inspect:
Existing directory structure.
Installed dependencies.
Existing models.
Existing APIs.
Existing services.
Existing components.
Existing authentication.
Existing permissions.
Existing tests.
Never blindly overwrite existing files.
Step 2: Understand the Requirement
Identify:
Which application interface is affected.
Which user permissions are required.
Whether tenant isolation is involved.
Which backend modules are affected.
Which frontend components are affected.
Which database changes are necessary.
Which existing functionality may be affected.
Step 3: Plan the Implementation
Before writing code, determine:
Files to create.
Files to modify.
Database changes.
API endpoints.
Permission requirements.
Validation rules.
Test requirements.
For complex features, explain the proposed implementation plan before proceeding.
Step 4: Implement Backend
Implement:
Models.
Migrations.
Serializers.
Services.
API views.
Permission classes.
Tenant isolation.
Validation.
Error handling.
Step 5: Implement Frontend
Implement:
Pages.
Components.
Forms.
Zod schemas.
API integration.
RTK Query endpoints.
Route protection.
Permission-based UI.
Responsive design.
Step 6: Test
Run appropriate:
Backend tests.
Frontend tests.
API tests.
Tenant-isolation tests.
Permission tests.
Authentication tests.
Step 7: Review
Verify:
No duplicate logic.
No security vulnerabilities.
No unauthorized access.
No TypeScript errors.
No broken existing functionality.
No failing critical tests.
No unnecessary dependencies.
No hardcoded secrets.
No responsive design problems.
Step 8: Report
After completing a feature, explain:
What was implemented.
Which files were created.
Which files were modified.
Which API endpoints were added or changed.
Which permissions were introduced.
Which database migrations were created.
Which tests were executed.
Whether the tests passed.
Any remaining limitations.
Never claim that a feature is complete if it has not been implemented and tested.
[12/24/26 12:44 AM] H.M: 26. DEVELOPMENT PHASES
Develop the project incrementally.
Recommended implementation sequence:
Phase 1: Foundation
Project setup.
Database configuration.
Authentication.
Google Sign-In.
User management.
Permission system.
Tenant architecture.
Phase 2: Business Management
Business registration.
Business verification.
Business profiles.
Employee management.
Branch management.
Phase 3: Marketplace
Product categories.
Product management.
Product discovery.
Search and filtering.
Customer accounts.
Shopping cart.
Phase 4: Transactions
Checkout.
Orders.
Payment integration.
Inventory synchronization.
Delivery management.
Phase 5: Business Operations
POS.
Sales.
Expenses.
Suppliers.
Purchases.
Financial reports.
Phase 6: Customer Experience
Order tracking.
Reviews.
Favorites.
Complaints.
Returns.
Refunds.
Notifications.
Phase 7: Platform Administration
Platform analytics.
Commissions.
Subscriptions.
Dispute management.
Audit logs.
Platform settings.
Phase 8: Production Readiness
Comprehensive testing.
Security review.
Performance optimization.
Docker deployment.
Production configuration.
Monitoring.
Backup and recovery.
The development phases may overlap where dependencies allow, but foundational security and tenant isolation must be implemented before business modules depend on them.
27. FINAL AI CODING AGENT INSTRUCTIONS
The Digital Business Management System is not an ordinary e-commerce website.
It is a complete multi-tenant digital business ecosystem that must connect independent businesses, customers, and platform administrators through one centralized platform.
Every implementation must respect the following non-negotiable requirements:
Maintain three distinct application interfaces.
Enforce strict multi-tenant data isolation.
Use permission-based authorization throughout the frontend and backend.
Use secure authentication with HttpOnly cookies.
Protect customer, business, financial, and payment information.
Keep business logic in appropriate backend services.
Use reusable and maintainable frontend components.
Synchronize inventory, POS, orders, and payments correctly.
Make all interfaces responsive.
Maintain a consistent blue-and-white design system.
Write tests for critical functionality.
Preserve existing working functionality.
Never bypass security to simplify implementation.
Never generate fake functionality and describe it as complete.
Never introduce unnecessary complexity.
Overall objective:
Build a secure, scalable, reliable, professional, and production-ready Digital Business Management System that enables businesses to digitize their daily operations, sell products through a centralized online marketplace, manage their business activities, and serve customers efficiently.
The platform should be modular and extensible so that additional business services, payment providers, delivery providers, and operational modules can be introduced as the ecosystem grows.
Always prioritize security, correctness, maintainability, usability, and long-term scalability over shortcuts or clever but difficult-to-maintain implementations.