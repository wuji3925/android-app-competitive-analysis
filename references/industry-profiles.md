# Industry Profiles

Select one primary profile and at most 1-2 secondary profiles. These profiles extend the general workflow; they do not replace evidence labels, feature inventory fields, or safety boundaries.

## 通用工具/效率

Focus on:

- Creation flow: new item, templates, naming, save states, duplicate/copy.
- Editing flow: formatting, undo/redo, batch edit, autosave, conflict handling.
- Input/output: import, export, sharing, file format handling, cloud sync.
- Collaboration: permissions, comments, mentions, history, version restore.
- Productivity aids: search, filters, shortcuts, recents, favorites.
- Cross-device consistency: account sync, offline mode, state recovery.

Stop before actions that expose private files or modify shared production assets without explicit permission.

## 电商/交易

Focus on:

- Product discovery: recommendation, category, search, filters, ranking, promotion slots.
- Product detail: price, inventory, specs/SKU, reviews, seller/store, service promises.
- Conversion: add to cart, buy now, coupon selection, address, invoice, payment-precheck.
- Order lifecycle: pending payment, paid, shipped, received, completed.
- After-sales: refund, return, exchange, customer service, dispute path.
- Trust: authenticity, price explanation, shipping fee, delivery time, return rules.

Stop before payment or final order submission unless the user explicitly authorizes a safe test transaction.

## 内容/社区

Focus on:

- Feeds: recommendation, following, local/trending, topic/channel switching.
- Content detail: comments, related content, author card, share, collect, report.
- Creation: draft, media upload, tags/topics, visibility, preview, publish gate.
- Interaction: like, comment, follow, private message, notification feedback.
- Creator center: analytics, monetization, fan tools, content management.
- Governance: reporting, blocking, privacy, moderation hints, youth/safety settings.

Stop before publishing, messaging strangers, mass following, or reporting unless the user explicitly authorizes a safe test.

## 本地生活/酒旅/到店

Focus on:

- Location: permission request, manual city, POI accuracy, map/list switching.
- Discovery: store filters, distance, price, availability, opening hours, ratings.
- Detail: package/product, service scope, refund/cancellation, store photos, reviews.
- Booking: date/time, party size, room/table/resource selection, reminders.
- Fulfillment: check-in, voucher, QR code, queue, navigation, contact store.
- After-sales: cancellation, refund, reschedule, complaint.

Stop before payment, booking confirmation, or voucher use unless the user authorizes a safe test.

## 出行/配送/地图

Focus on:

- Origin/destination entry, map search, saved places, address correction.
- Route options, ETA, pricing, distance, tolls, carbon/safety claims.
- Dispatch or order creation: vehicle/rider/courier choice, wait state, cancellation.
- Live tracking: map clarity, status explanation, contact, safety tools.
- Completion: receipt, rating, complaint, lost item, reimbursement.
- Exception handling: no driver, timeout, changed destination, poor GPS, network failure.

Stop before confirming paid rides/deliveries or triggering emergency/safety services.

## 金融/支付/保险

Focus on:

- Identity/KYC: real-name gates, OCR, face verification entry, fallback path.
- Product/asset display: balance, holdings, bills, policy, coverage, risk level.
- Risk disclosure: warnings, suitability, fee, contract, rate, renewal/cancellation.
- Transaction precheck: amount input, confirmation page, second factor, limits.
- Sensitive actions: password, device binding, transfer, withdrawal, beneficiary.
- Support: fraud warning, complaint, dispute, human support, document download.

Do not execute real trades, transfers, withdrawals, loans, insurance purchases, or identity submission.

## 医疗/教育/政务

Focus on:

- Eligibility and identity: real-name, student/patient/citizen profile, guardian/agent roles.
- Appointment/application: service selection, time slot, required materials, fees.
- Uploads: photo/document rules, validation, progress save.
- Results: report/certificate/status query, download, notification.
- Privacy: authorization wording, data scope, retention, institution sharing.
- Support: reschedule, cancellation, appeal, complaint, hotline.

Do not submit sensitive applications, medical bookings, government requests, or real personal documents.

## 企业/SaaS/后台类

Focus on:

- Workspace: organization switch, role, permissions, dashboard, navigation density.
- Lists: search, filter, sort, pagination, saved views, batch selection.
- Details: edit states, attachments, comments, history, ownership.
- Workflow: approval, assignment, status transition, SLA, notifications.
- Data operations: import, export, reports, audit log.
- Admin: user management, roles, billing, integrations, security settings.

Stop before actions that modify production data, invite users, change billing, or alter permissions unless explicitly authorized.

## 汽车/车主服务

For a scoped or full discovery run, use [the discovery protocol](discovery.md), [automotive candidates](automotive/functions.json) and [scenario matrix](automotive/scenarios.json). Use the bullets below for supplementary questions only.

Focus on:

- Potential buyer path: model pages, configuration, price, benefits, finance, trade-in, inventory, test drive, store/dealer, advisor, customization.
- Order and delivery: order status, contract/agreement, delivery progress, document upload, invoice, insurance, registration.
- Owner/vehicle state: vehicle overview, range/fuel/battery, tire pressure, lock/window/trunk/AC entry, digital key, parking, sentry, trip reports, OTA.
- Charging and maintenance: charging map, station status, route, price, queue, home charger, maintenance booking, service stores.
- Emergency/service: roadside assistance, repair, warranty, ETC, software, owner guide.
- Community and private operations: official announcements, events, owner community, advisor chats, service notifications.
- Commerce and benefits: vehicle goods, service products, software subscription, points, membership, brand lifestyle goods.

Do not trigger real vehicle-control commands, roadside assistance, service orders, purchases, document submission, or payment unless the user explicitly authorizes a safe test.
