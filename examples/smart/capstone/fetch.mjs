// Downloads the WHO content the capstone runs, into ./who/ (not committed: WHO's
// content stays under WHO's licence, CC BY-NC-SA 3.0 IGO and BSD-3 for software).
//
//   - the immunizations IG package, version 1.0.0, from the FHIR package registry
//     (falling back to the release build kept in the IG's GitHub repository)
//   - the IG's test bundles and Karate test file for the measles decision table,
//     from the IG's source at tag v1.0.0
//
// Usage: node fetch.mjs
import { mkdirSync, writeFileSync, existsSync, readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const who = join(here, "who");
const VERSION = "1.0.0";
const PACKAGE_SOURCES = [
  `https://packages.fhir.org/smart.who.int.immunizations/${VERSION}`,
  "https://raw.githubusercontent.com/WorldHealthOrganization/smart-immunizations/gh-pages/branches/v1.0.0-releasecandidate/package.tgz",
];
const RAW = "https://raw.githubusercontent.com/WorldHealthOrganization/smart-immunizations/v1.0.0";
const TESTS = "input/testing/features/plandefinition/IMMZMeasles";
export const TEST_IDS = ["08.1", "09.3", "10.3", "11.2", "12.3", "13.3", "14.1"];

async function download(url) {
  const res = await fetch(url, { redirect: "follow" });
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  return Buffer.from(await res.arrayBuffer());
}

async function fetchPackage() {
  const target = join(who, "package");
  if (existsSync(join(target, "package.json"))) return;
  mkdirSync(who, { recursive: true });
  for (const url of PACKAGE_SOURCES) {
    try {
      const tgz = await download(url);
      writeFileSync(join(who, "package.tgz"), tgz);
      execFileSync("tar", ["xzf", join(who, "package.tgz"), "-C", who]);
      const pkg = JSON.parse(readFileSync(join(target, "package.json"), "utf8"));
      if (pkg.name !== "smart.who.int.immunizations" || pkg.version !== VERSION) {
        throw new Error(`unexpected package ${pkg.name}#${pkg.version}`);
      }
      console.log(`package ${pkg.name}#${pkg.version} from ${new URL(url).host}`);
      return;
    } catch (e) {
      console.log(`  could not use ${url}: ${e.message}`);
    }
  }
  throw new Error("could not download the immunizations package");
}

async function fetchTests() {
  const dir = join(who, "tests");
  mkdirSync(dir, { recursive: true });
  const files = [
    ...TEST_IDS.map((id) => `${TESTS}/data/tests-Measles${id}-bundle.json`),
    `${TESTS}/IMMZD2DTMeaslesOngoingTransmission.feature`,
  ];
  for (const f of files) {
    const out = join(dir, f.split("/").pop());
    if (!existsSync(out)) writeFileSync(out, await download(`${RAW}/${f}`));
  }
  console.log(`${files.length} test files from the IG source at v1.0.0`);
}

await fetchPackage();
await fetchTests();
