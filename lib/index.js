/**
 * Registers the qr-scan and windows-app-control-blocked skills with the Harness skill registry.
 * The SKILL.md files stay on disk under ../skills and are read on every catalog refresh, so editing a
 * skill takes effect without reinstalling the bundle.
 */

import { readFile } from 'node:fs/promises'
import { join, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const SKILL_NAMES = ['qr-scan', 'windows-app-control-blocked']

/** Rank used by bundled skills; imported when the registry package is resolvable, else a stable local value. */
let bundledRank = 100
try {
  const registry = await import('@deepseek-ai/dsh-skill')
  if (typeof registry.BUNDLED_SKILL_RANK === 'number') bundledRank = registry.BUNDLED_SKILL_RANK
} catch {
  // Stand-alone install: the registry package is not on this module's resolution path. A fixed rank is fine.
}

/** Frontmatter is a flat YAML map in the skills shipped here, so a line parser is enough and adds no dependency. */
function parseSkill(raw, path) {
  const frontmatter = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/u.exec(raw)
  if (!frontmatter) throw new Error(path + ': missing YAML frontmatter')
  const meta = {}
  for (const line of frontmatter[1].split(/\r?\n/)) {
    const split = line.indexOf(':')
    if (split > 0) meta[line.slice(0, split).trim()] = line.slice(split + 1).trim()
  }
  if (!meta.description) throw new Error(path + ': frontmatter has no description')
  return { description: meta.description, content: raw.slice(frontmatter[0].length).trim() }
}

export const name = 'qr-desktop'
export const inject = ['skills']

/**
 * @param {import('@deepseek-ai/cordis').Context} ctx
 */
export function apply(ctx) {
  const assetRoot = fileURLToPath(new URL('../skills/', import.meta.url))
  const reported = new Map()

  async function read(skillName, signal) {
    const path = join(assetRoot, skillName, 'SKILL.md')
    try {
      const raw = await readFile(path, { encoding: 'utf8', signal })
      return { ok: true, ...parseSkill(raw, path) }
    } catch (error) {
      if (signal?.aborted) throw error
      const text = String(error)
      if (reported.get(skillName) !== text) {
        reported.set(skillName, text)
        ctx.logger?.warn?.('qr-desktop: skill "' + skillName + '" is unavailable: ' + text)
      }
      return { ok: false, error }
    }
  }

  ctx.skills.registerProvider(() => ({
    name: 'qr-desktop',
    async list(options) {
      const candidates = []
      let complete = true
      for (const skillName of SKILL_NAMES) {
        const result = await read(skillName, options?.signal)
        if (!result.ok) {
          complete = false
          continue
        }
        const directory = join(assetRoot, skillName)
        candidates.push({
          name: skillName,
          description: result.description,
          invocation: { modelInvocable: true, userInvocable: true },
          provider: 'qr-desktop',
          source: 'bundled',
          rank: bundledRank,
          resourceBase: { kind: 'directory', path: directory.split(sep).join('/') },
          locator: join(directory, 'SKILL.md'),
        })
      }
      return { candidates, complete }
    },
    async get(candidate, options) {
      const result = await read(candidate.name, options?.signal)
      if (!result.ok) return undefined
      const { rank: _rank, locator: _locator, ...summary } = candidate
      return { ...summary, content: result.content }
    },
  }))
}
