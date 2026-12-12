import Lean

open Lean

namespace CorpusAudit

def strings (j : Json) (key : String) : Except String (Array String) := do
  (← (← j.getObjVal? key).getArr?).mapM Json.getStr?

def canonical (ci : ConstantInfo) (e : Expr) : Expr :=
  e.instantiateLevelParams ci.levelParams
    ((List.range ci.levelParams.length).map fun i => Level.param (s!"audit_u{i}").toName)

def origin (env : Environment) (n : Name) : String :=
  match env.getModuleIdxFor? n with
  | some i => env.header.moduleNames[i.toNat]!.toString
  | none => env.header.mainModule.toString

def closure (env : Environment) (own : Array String) (root : Name) : Json := Id.run do
  let mut todo := [root]
  let mut seen : NameSet := {}
  let mut axioms : Array String := #[]
  let mut errors : Array String := #[]
  repeat
    match todo with
    | [] => break
    | n :: rest =>
      todo := rest
      if seen.contains n then continue
      if seen.size > 200000 then errors := errors.push "closure_limit"; break
      seen := seen.insert n
      let some ci := env.find? n | errors := errors.push s!"missing:{n}"; continue
      if ci.isUnsafe then errors := errors.push s!"unsafe:{n}"
      if ci.isAxiom then axioms := axioms.push n.toString
      todo := ci.type.getUsedConstants.toList ++ todo
      if let .inductInfo info := ci then todo := info.ctors ++ todo
      if let some value := ci.value? (allowOpaque := true) then
        todo := value.getUsedConstants.toList ++ todo
        if own.contains (origin env n) then
          match Kernel.check env {} value with
          | .error _ => errors := errors.push s!"kernel:{n}"
          | .ok ty =>
            if !Kernel.isDefEqGuarded env {} ty ci.type then
              errors := errors.push s!"kernel_type:{n}"
  let allowed := #["propext", "Classical.choice", "Quot.sound"]
  return Json.mkObj [
    ("valid", toJson (errors.isEmpty && axioms.all allowed.contains)),
    ("axioms", toJson (axioms.qsort (· ≤ ·))),
    ("errors", toJson errors), ("closure_size", toJson seen.size)]

def check (env : Environment) (own : Array String) (item : Json) : Json := Id.run do
  let name := (item.getObjValAs? String "declaration").toOption.getD ""
  let expected := (item.getObjValAs? String "expected_declaration").toOption.getD ""
  let some actual := env.find? name.toName |
    return Json.mkObj [("declaration", toJson name), ("valid", toJson false)]
  let some goal := env.find? expected.toName |
    return Json.mkObj [("declaration", toJson name), ("valid", toJson false)]
  let same := Kernel.isDefEqGuarded env {} (canonical actual actual.type) (canonical goal goal.type)
  let trust := closure env own name.toName
  let trusted := (trust.getObjValAs? Bool "valid").toOption == some true
  return Json.mkObj [
    ("declaration", toJson name), ("expected_declaration", toJson expected),
    ("is_theorem", toJson actual.isTheorem), ("type_matches_original", toJson same),
    ("trust", trust), ("valid", toJson (actual.isTheorem && same && trusted))]

end CorpusAudit

def commandMessages (messages : MessageLog) : IO String := do
  let mut text := ""
  for message in messages.toList do
    text := text ++ (← message.toString) ++ "\n"
  return text

def processBody (base : Environment) (moduleName : Name) (path : String) :
    IO (Environment × MessageLog) := do
  let source ← IO.FS.readFile path
  let opts := ({} : Options).setBool `autoImplicit false |>.setBool `Elab.async false
  Elab.process source (base.setMainModule moduleName) opts (some path)

def auditTask (env : Environment) (foundationNames : Array Name) (prior : Environment)
    (item : Json) : IO Json := do
  let target ← IO.ofExcept <| item.getObjValAs? String "target"
  let expected ← IO.ofExcept <| item.getObjValAs? String "expected_target"
  let row := CorpusAudit.check env #["Submission"] (Json.mkObj [
    ("declaration", toJson target), ("expected_declaration", toJson expected)])
  let ownTarget := (prior.find? target.toName).isNone && (env.find? target.toName).isSome
  let hole := CorpusAudit.closure env #[] expected.toName
  let holeRejected := (hole.getObjValAs? Bool "valid").toOption == some false
  let mut exposed : Array String := #[]
  if let some goal := env.find? expected.toName then
    for name in foundationNames do
      if let some ci := env.find? name then
        if ci.isTheorem && Kernel.isDefEqGuarded env {} (CorpusAudit.canonical ci ci.type) (CorpusAudit.canonical goal goal.type) then
          exposed := exposed.push name.toString
  let mut bridgeValid := true
  if let .ok original := item.getObjValAs? String "original_target" then
    if let some actual := env.find? original.toName then
      if let some goal := env.find? expected.toName then
        bridgeValid := Kernel.isDefEqGuarded env {} (CorpusAudit.canonical actual actual.type) (CorpusAudit.canonical goal goal.type)
      else bridgeValid := false
    else bridgeValid := false
  let valid := (row.getObjValAs? Bool "valid").toOption == some true && ownTarget && exposed.isEmpty && holeRejected && bridgeValid
  return Json.mkObj [
    ("schema", toJson "lean-core-task-native-audit/v2"), ("valid", toJson valid),
    ("target", row), ("target_defined_in_submission", toJson ownTarget),
    ("original_reference_type_matches", toJson bridgeValid),
    ("public_foundation_direct_answers", toJson exposed),
    ("placeholder_negative_control_rejected", toJson holeRejected)]

def emitResult (value : Json) : IO Unit := do
  let out ← IO.getStdout
  out.putStrLn ("@@PUBLIC_LEAN@@" ++ value.compress)
  out.flush

def main (args : List String) : IO Unit := do
  let [configFile] := args | throw (IO.userError "expected public session config")
  let config ← IO.ofExcept <| Json.parse (← IO.FS.readFile configFile)
  let foundationFile ← IO.ofExcept <| config.getObjValAs? String "foundation_body"
  let specificationFile ← IO.ofExcept <| config.getObjValAs? String "specification_body"
  initSearchPath (← findSysroot)
  unsafe enableInitializersExecution
  let base ← importModules #[{module := `Mathlib}, {module := `Batteries.Tactic.Alias}]
    {} (trustLevel := 0) (loadExts := true)
  let (foundation, fmsg) ← processBody base `Foundation foundationFile
  if fmsg.hasErrors then throw (IO.userError (← commandMessages fmsg))
  let foundationNames := (foundation.constants.toList.filterMap fun (n, _) =>
    if (base.find? n).isNone then some n else none).toArray
  let (prior, smsg) ← processBody foundation `PublicExpected specificationFile
  if smsg.hasErrors then throw (IO.userError (← commandMessages smsg))
  emitResult (Json.mkObj [("event", toJson "ready"), ("private_reference_loaded", toJson false)])
  let input ← IO.getStdin
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let request ← IO.ofExcept <| Json.parse line
    if (request.getObjValAs? Bool "quit").toOption == some true then break
    let output ← IO.ofExcept <| request.getObjValAs? String "output"
    let source ← IO.ofExcept <| request.getObjValAs? String "body"
    let (env, messages) ← processBody prior `Submission source
    let diagnostics ← commandMessages messages
    IO.FS.writeFile (output ++ "/diagnostics.txt") diagnostics
    let compiled := !messages.hasErrors
    let mut accepted := false
    let mut typeMatches := false
    if compiled then
      let audit ← auditTask env foundationNames prior config
      IO.FS.writeFile (output ++ "/audit.json") audit.pretty
      accepted := (audit.getObjValAs? Bool "valid").toOption == some true
      if let .ok target := audit.getObjVal? "target" then
        typeMatches := (target.getObjValAs? Bool "type_matches_original").toOption == some true
    emitResult (Json.mkObj [("event", toJson "check"), ("compiled", toJson compiled),
      ("accepted", toJson accepted), ("statement_matches", toJson typeMatches),
      ("diagnostics", toJson diagnostics)])
