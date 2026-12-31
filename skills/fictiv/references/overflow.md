adge, open **View feedback** and read all cards ("Show more"). Summarize them for the user.

**7. Price and lead time**
- Read the six tiers: North America Fastest / Standard / Cost-effective, and Overseas Fastest / Standard / Cost-effective.
- Select the tier that fits the user's date and budget. Selecting opens a confirm dialog; click Continue.
- If any part says **"Please request a quote"**, the whole quote is on the manual path. Consider **Move to…** to split it off, or get approval and click **Request quote** (about 2 business hours for CNC, 24–48 h for molding).

**8. Report** using the summary format in quoting.md §10: quote link, per-part config and price, chosen tier plus alternatives, subtotal, ship-by date, and open items.

**9. Checkout** (only if the user wants to buy)
- Click **Begin checkout**.
- Set the address (US or Canada only), then shipping and any import choice: Fictiv DDP or customer EXW. Canada requires EXW; record excluded duties.
- Payment: a saved card, the user's own card entry via Stripe or their password manager, or PO (upload the PO PDF and enter the PO number).
- Tick tax-exempt if applicable.
- Read the final total.
- Go through the **approval gate** (checkout-and-payment.md §2), then click **Place order**.

**10. After ordering**
- Report the order number, total, ship and delivery dates, and the program manager.
- Explain that cancellation is not guaranteed. Inspect immediately after delivery and contact Fictiv for RMA instructions; the standard Terms include a 72-hour warranty/return period (see orders-library-teams.md).
- Offer tracking later.

## Reading state cheaply

The JS helpers read the visible DOM and scroll dropdowns; they make no API requests. Selectors, labels, UUID routes and example prices are a historical UI snapshot, not a versioned response schema. Missing fields mean unknown, not a successful check. A virtualized table may expose only visible rows: compare the extracted count with the quote and inspect every part before checkout.

Screenshots are expensive and hard to parse on Fictiv's wide layout. Prefer:
- `get_page_text` for simple pages (Orders, Account, the Home account-manager card).
- `find` with the visible label to get a `ref` for clicking.
- A screenshot only to understand an unfamiliar layout, or to show the user something.

The part modal renders in a portal. Read it with JS by slicing `document.body.innerText` from "Technical drawing (optional)" or "Manufacturability feedback".

## Key facts to keep in mind

- **Stage banners, in order:**
  1. "Required: Are these parts for prototype or commercial use?"
  2. "Configure parts to receive lead times"
  3. "Determining available lead times"
  4. "Select regional preference" (priced)
- **Summary buttons:** **Request quote** (manual path, or disabled while parts are unconfigured) or **Begin checkout** (all instant).
- The **whole quote ships on its slowest part**. Finishes can add days; use the quote's actual finish delta.
- Lead times count business days. Orders placed after the **daily cutoff shown on the checkout banner** start the next business day. Holidays are excluded.
- **Shipping:** US and Canada only. Canada is EXW.
- **Quotes** normally expire after 30 days unless the quote states otherwise. **Orders** are non-cancellable under the Terms; Fictiv may accommodate a prompt request before production. Inspect immediately: standard warranty/return terms include 72-hour deadlines and exclusions (orders-library-teams.md).
- **Account type:** a personal-email account only sees CNC, 3DP and sheet metal. Molding, casting, PO terms and Materials.AI need a verified company email.
- **Default tolerance** is ISO 2768-medium. Anything tighter, plus custom threads, cosmetic specs, masking, inserts and certs, needs a PDF drawing and usually a human quote.
- **Contacts:** the account manager (on the home and quote pages), the program manager (on each order), hello@, help@, sales@ and ar@fictiv.com.
