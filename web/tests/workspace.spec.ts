import { expect, test } from "@playwright/test";

test("keyboard controls, focus restoration and manual click counter", async ({ page }) => {
  await page.goto("/");
  const help = page.getByRole("button", { name: "How to use" });
  await help.press("Enter");
  await page.getByText("connect the Mac companion").press("Enter");
  await expect(page.getByLabel("Session token")).toHaveAttribute("type", "password");
  await page.keyboard.press("Escape");
  await expect(help).toBeFocused();

  const expand = page.getByRole("button", { name: "Expand camera view" });
  await expand.press("Enter");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("dialog").getByText("Start camera")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(expand).toBeFocused();

  await page.getByText("Pinch here").press("Enter");
  await expect(page.locator("output")).toHaveText("1 click");
  await page.getByRole("button", { name: "Reset click count" }).press("Space");
  await expect(page.locator("output")).toHaveText("0 clicks");
});

test("no horizontal overflow on phones, tablets or laptops", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await expect(page.getByText("Start camera")).toBeInViewport();
  }
});

test("a denied camera can be retried and a late permission grant is released", async ({ page }) => {
  await page.addInitScript(() => {
    let first = true;
    navigator.mediaDevices.getUserMedia = async () => {
      if (first) {
        first = false;
        throw new DOMException("Denied", "NotAllowedError");
      }
      const stream = document.createElement("canvas").captureStream();
      const track = stream.getVideoTracks()[0];
      Object.assign(window, { track });
      await new Promise(resolve => window.addEventListener("grant", resolve, { once: true }));
      return stream;
    };
  });
  await page.goto("/");
  await page.getByText("Start camera").click();
  await expect(page.getByRole("alert")).toContainText("Allow camera access");
  await page.getByRole("button", { name: "Try again" }).click();
  await page.getByText("Cancel").click();
  await page.evaluate(() => window.dispatchEvent(new Event("grant")));
  await page.waitForFunction("window.track.readyState === 'ended'");
  await expect(page.getByText("Camera off")).toBeVisible();
});

test("one click per pinch, hand loss and stopping release the Mac pointer", async ({ page }) => {
  // Supply deterministic landmarks without loading the network model or using a real pointer.
  await page.route("**/src/tracker.ts*", route => route.fulfill({
    contentType: "application/javascript",
    body: `
      export function drawHand() {}
      export function createTracker() {
        return {
          close() {},
          detectForVideo() {
            const pose = document.body.dataset.pose;
            const hand = Array.from({length: 21}, () => ({x: .5, y: .5}));
            hand[4].x = pose === "pinch" ? .5 : .65;
            return { landmarks: pose ? [hand] : [] };
          },
        };
      }
    `,
  }));
  const commands: boolean[] = [];
  await page.routeWebSocket("ws://127.0.0.1:8765", ws => {
    ws.onMessage(raw => {
      const data = JSON.parse(String(raw));
      if (data.type === "auth") {
        ws.send(JSON.stringify(data.token === "test" ? { type: "ready" } : { type: "error", message: "Invalid session token." }));
      } else {
        expect(data.x).toBe(.5);
        expect(data.y).toBe(.5);
        commands.push(data.left_down);
      }
    });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Connect", exact: true }).click();
  const token = page.getByLabel("Session token");
  await token.fill("wrong");
  await token.press("Enter");
  await expect(page.getByRole("alert")).toContainText("Invalid session token");
  await token.fill("test");
  await token.press("Enter");
  await expect(page.getByText("Connected to this Mac")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByText("Start camera").click();
  await expect(page.getByText("Looking for hand")).toBeVisible();
  await expect(page.getByText("Pinch here")).toBeInViewport();
  expect(commands).toEqual([]);

  const pose = (value: string) => page.evaluate(v => { document.body.dataset.pose = v; }, value);
  await pose("move");
  await expect.poll(() => commands.at(-1)).toBe(false);
  await pose("pinch");
  await expect.poll(() => commands.filter(Boolean).length).toBeGreaterThan(2);
  await expect(page.locator("output")).toHaveText("1 click");
  await pose("");
  await expect.poll(() => commands.at(-1)).toBe(false);
  await expect(page.locator(".cursor")).toBeHidden();
  await pose("pinch");
  await expect(page.locator("output")).toHaveText("2 clicks");
  await page.getByText("Stop camera").click();
  await expect.poll(() => commands.at(-1)).toBe(false);
  await page.getByText("Manage").click();
  await page.getByText("Disconnect Mac pointer").click();
  await expect(page.getByText("Not connected")).toBeVisible();
});

test("theme persists and the idle workspace never fetches the tracker", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", request => requests.push(request.url()));
  await page.goto("/");
  await page.getByRole("button", { name: "Switch to dark mode" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByRole("button", { name: "Switch to light mode" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(requests.filter(url => /tracker\.ts|mediapipe|\.wasm|\.task/.test(url))).toEqual([]);
});
