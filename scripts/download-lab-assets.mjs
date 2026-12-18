import { mkdir, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";

const API = "https://grab3d.com/api/v1/models.json";
const OUTPUT = "public/models/cozy-science-lab";

await mkdir(OUTPUT, { recursive: true });

const response = await fetch(API);
if (!response.ok) throw new Error(`Asset API failed: ${response.status}`);

const { models } = await response.json();

const kit = models.filter(
  (model) => model.kit?.slug === "cozy-science-lab"
);

if (!kit.length) throw new Error("No Cozy Science Lab models found.");

const index = [];

for (const model of kit) {
  const glb = model.files?.find(
    (file) => file.format === "glb" && file.variant === "full"
  );

  if (!glb) {
    console.warn(`Skipping ${model.slug}: no full GLB found`);
    continue;
  }

  const assetResponse = await fetch(glb.url);
  if (!assetResponse.ok) {
    console.warn(`Failed to download ${model.slug}`);
    continue;
  }

  const buffer = Buffer.from(await assetResponse.arrayBuffer());
  const filename = `${model.slug}.glb`;

  await writeFile(`${OUTPUT}/${filename}`, buffer);

  const entry = {
    slug: model.slug,
    name: model.name?.en ?? model.slug,
    category: model.categoryName,
    style: model.style,
    triangles: model.specs?.triangles,
    dimensionsMeters: model.specs?.dimensionsMeters,
    bytes: buffer.length,
    sha256: createHash("sha256").update(buffer).digest("hex"),
    license: model.license,
    source: model.page,
    file: filename
  };

  index.push(entry);
  console.log(`Downloaded ${filename} (${buffer.length} bytes)`);
}

await writeFile(
  `${OUTPUT}/asset-index.json`,
  JSON.stringify(index, null, 2)
);

console.log(`\nDownloaded ${index.length} models.`);
console.log(`Assets saved to ${OUTPUT}`);
