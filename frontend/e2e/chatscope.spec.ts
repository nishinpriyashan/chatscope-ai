import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SAMPLE_FILE = path.resolve(
  __dirname,
  "../../sample-data/sample_1on1_android.txt"
);

test("full user journey: register, upload, analyze, filter, export PDF, delete", async ({
  page,
}) => {
  const uniqueSuffix = Date.now();
  const username = `e2e_user_${uniqueSuffix}`;
  const email = `e2e_${uniqueSuffix}@example.com`;
  const password = "E2ePassword!2026";

  // 1. Register
  await page.goto("/auth");
  await page.getByRole("button", { name: /^Register$/i }).click();
  await page.getByPlaceholder("alex_carter").fill(username);
  await page.getByPlaceholder("you@example.com").fill(email);
  await page.getByPlaceholder("Minimum 8 characters").fill(password);
  await page.getByRole("button", { name: /Create Account/i }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText(`@${username}`)).toBeVisible();

  // 2. Upload WhatsApp file
  await page.goto("/upload");
  await page.getByTestId("chat-file-input").setInputFiles(SAMPLE_FILE);
  await expect(page.getByText("sample_1on1_android.txt")).toBeVisible();
  await page.getByRole("button", { name: /Upload & Parse/i }).click();

  await expect(page.getByText(/Conversation Parsed & Saved/i)).toBeVisible();

  // 3. Process conversation from detail view
  await page.getByRole("button", { name: /Inspect Parsed Messages/i }).click();
  await expect(page).toHaveURL(/\/conversations\//);
  await page.getByRole("button", { name: /Run Analytics/i }).click();

  // 4. View Dashboard & Filter Participants
  await page.goto("/analysis/overview");
  await expect(page.getByText("Messages by Participant")).toBeVisible();
  const participantSelect = page.getByLabel("Filter participant");
  await expect(
    participantSelect.locator('option[value="Alex Carter"]')
  ).toBeAttached();
  await participantSelect.selectOption("Alex Carter");
  await expect(page.getByText("Messages Over Time")).toBeVisible();

  // 5. Generate PDF & Download Report
  await page.goto("/reports");
  await page.getByRole("button", { name: /Generate PDF Report/i }).click();
  await expect(page.getByText(/chatscope-report-.*\.pdf/i).first()).toBeVisible();

  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download/i }).first().click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/\.pdf$/);

  // 6. Delete Conversation
  await page.goto("/history");
  await expect(page.getByText(/sample 1on1 android/i)).toBeVisible();
  await page.getByRole("button", { name: /Delete/i }).first().click();
  await expect(page.getByText(/No uploaded conversations found yet/i)).toBeVisible();
});
