import { writeFile, unlink } from 'node:fs/promises';

// Playwright copies path attachments to test-results and records their paths
// in the JSON report. Body attachments would inline each SVG and PNG as base64.
export async function attachRender(testInfo, name, body, contentType) {
  const path = testInfo.outputPath(name + (contentType === 'image/png' ? '.png' : '.svg'));
  await writeFile(path, body);
  await testInfo.attach(name, { path, contentType });
  await unlink(path);
}
