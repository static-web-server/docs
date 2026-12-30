export type Token = [text: string, style?: string]

/** Splits a shell command into its words and spaces, with a class for the colour of each */
export function shellTokens(command: string): Token[] {
  // The next word is a command, at the start and after a pipe
  let first = true
  return (command.match(/(?:'[^']*'|"[^"]*"|[^\s'"])+|\s+/g) ?? []).flatMap((word): Token[] => {
    if (!word.trim()) return [[word]]
    if (word === '|' || word === '&' || word === '\\') {
      first ||= word === '|'
      return [[word, 'sws-t-dim']]
    }
    if (first) {
      const variable = /^(\w+)(=)(.*)$/.exec(word)
      if (variable) return [[variable[1], 'sws-t-key'], [variable[2], 'sws-t-dim'], [variable[3], 'sws-t-str']]
      first = false
      return [[word, 'sws-t-cmd']]
    }
    return [[word, word.startsWith('-') ? 'sws-t-flag' : 'sws-t-str']]
  })
}

const value = (text: string): Token => [text, /^"?(true|false)"?$/.test(text.trim()) ? 'sws-t-bool' : 'sws-t-str']

function yamlLine(line: string): Token[] {
  const [, indent, key, rest] = /^([\s-]*)([\w.-]+:)?(.*)$/.exec(line)!
  return [[indent, 'sws-t-dim'], [key ?? '', 'sws-t-key'], value(rest)]
}

function dockerfileLine(line: string): Token[] {
  const [, instruction, rest] = /^(\w+)(.*)$/.exec(line)!
  if (instruction === 'RUN') return [[`${instruction} `, 'sws-t-cmd'], [rest.trim()]]
  return [
    [instruction, 'sws-t-cmd'],
    ...rest.split(/( AS |--\w+=\S+)/).map((part, i): Token => (i % 2 ? [part, 'sws-t-flag'] : [part, 'sws-t-str'])),
  ]
}

export type Language = 'shell' | 'yaml' | 'dockerfile'

export function highlight(code: string, language: Language): Token[] {
  if (language === 'shell') return shellTokens(code)
  const tokens = language === 'yaml' ? yamlLine : dockerfileLine
  return code.split('\n').flatMap((line, i): Token[] => [
    [i ? '\n' : ''],
    ...(line.trim() === '' ? [] : line.trim().startsWith('#') ? [[line, 'sws-t-comment'] as Token] : tokens(line)),
  ])
}
