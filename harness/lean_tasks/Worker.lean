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
  -- These fragments belong to one module. Changing its name invalidates the
  -- private names used by lazily realized matcher equations in recursive defs.
  let moduleName := if moduleName == `Foundation then `Foundation else base.header.mainModule
  Elab.process source (base.setMainModule moduleName) opts (some path)

def auditTask (env : Environment) (foundationNames : Array Name) (prior : Environment)
    (item : Json) : IO Json := do
  let target ← IO.ofExcept <| item.getObjValAs? String "target"
  let expected ← IO.ofExcept <| item.getObjValAs? String "expected_target"
  let row := CorpusAudit.check env #[env.header.mainModule.toString] (Json.mkObj [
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

-- Research mode checks the candidate in a fresh environment with no Expected constants.
-- Each claim must be a theorem introduced by this file. Its type is not a trusted goal.
def researchAudit (foundation : Environment) (item : Json) (output : String) : IO Json := do
  let get (key : String) : IO String := IO.ofExcept <| item.getObjValAs? String key
  let target ← get "target"
  let expected ← get "expected_target"
  let direction ← get "research"
  let (spec, errors) ← processBody foundation `Expected (← get "expected_body")
  if errors.hasErrors then throw (IO.userError "invalid trusted specification")
  let some goal := spec.find? expected.toName | throw (IO.userError "missing specification")
  let goalType := CorpusAudit.canonical goal goal.type
  let mut wanted := goalType
  if direction == "refute" then wanted := mkApp (mkConst ``Not) goalType
  let (env, log) ← processBody foundation `Submission (← get "submission_body")
  IO.FS.writeFile (output ++ "/diagnostics.txt") (← commandMessages log)
  let mut rows : Array Json := #[]
  if !log.hasErrors then
    for name in (← IO.ofExcept <| CorpusAudit.strings item "claims") do
      let mut ok := false
      let mut same := false
      let mut trust := Json.null
      if let some ci := env.find? name.toName then
        if (foundation.find? name.toName).isNone && ci.isTheorem then
          trust := CorpusAudit.closure env #[env.header.mainModule.toString] name.toName
          same := Kernel.isDefEqGuarded env {} (CorpusAudit.canonical ci ci.type) wanted
          ok := (trust.getObjValAs? Bool "valid").toOption == some true
      rows := rows.push <| Json.mkObj [
        ("name", toJson name), ("trusted", toJson ok), ("trust", trust),
        ("target_match", toJson (direction != "local" && name == target && same))]
  return Json.mkObj [("status", toJson "audited"), ("direction", toJson direction),
    ("compiled", toJson (!log.hasErrors)), ("declarations", toJson rows)]

def runTask (base : Environment) (item : Json) : IO Json := do
  let id ← IO.ofExcept <| item.getObjValAs? String "id"
  let output ← IO.ofExcept <| item.getObjValAs? String "output"
  let started ← IO.monoMsNow
  let progress (stage : String) : IO Unit := do
    IO.FS.writeFile (output ++ "/progress.json") (Json.mkObj [
      ("id", toJson id), ("stage", toJson stage)]).pretty
  let fail (status : String) (messages : MessageLog) : IO Json := do
    IO.FS.writeFile (output ++ "/" ++ status ++ ".txt") (← commandMessages messages)
    return Json.mkObj [("status", toJson status), ("id", toJson id)]
  progress "foundation"
  let foundationFile ← IO.ofExcept <| item.getObjValAs? String "foundation_body"
  let (foundation, messages) ← processBody base `Foundation foundationFile
  IO.FS.writeFile (output ++ "/foundation.txt") (← commandMessages messages)
  if messages.hasErrors then return ← fail "foundation_error" messages
  if (item.getObjValAs? String "research").isOk then
    return ← researchAudit foundation item output
  let foundationNames := (foundation.constants.toList.filterMap fun (n, _) =>
    if (base.find? n).isNone then some n else none).toArray
  let objectPath ← IO.ofExcept <| item.getObjValAs? String "foundation_object"
  if !(← System.FilePath.pathExists objectPath) then
    progress "write_public_object"
    writeModule foundation objectPath
  progress "expected"
  let expectedFile ← IO.ofExcept <| item.getObjValAs? String "expected_body"
  let (prior, messages) ← processBody foundation `Expected expectedFile
  IO.FS.writeFile (output ++ "/expected.txt") (← commandMessages messages)
  if messages.hasErrors then return ← fail "expected_error" messages
  progress "submission"
  let submissionFile ← IO.ofExcept <| item.getObjValAs? String "submission_body"
  let (env, messages) ← processBody prior `Submission submissionFile
  IO.FS.writeFile (output ++ "/submission.txt") (← commandMessages messages)
  if messages.hasErrors then return ← fail "rejected_build" messages
  progress "kernel_audit"
  let audit ← auditTask env foundationNames prior item
  IO.FS.writeFile (output ++ "/audit.json") audit.pretty
  let elapsed := (← IO.monoMsNow) - started
  let valid := (audit.getObjValAs? Bool "valid").toOption == some true
  progress "finished"
  return Json.mkObj [
    ("status", toJson (if valid then "accepted" else "rejected_proof")),
    ("id", toJson id), ("elapsed_ms", toJson elapsed),
    ("foundation_constants", toJson foundationNames.size),
    ("fresh_base_environment", toJson true)]

def main (args : List String) : IO Unit := do
  let [input] := args | throw (IO.userError "expected batch request.json")
  let spec ← IO.ofExcept <| Json.parse (← IO.FS.readFile input)
  let modules ← IO.ofExcept <| CorpusAudit.strings spec "base_modules"
  let items ← IO.ofExcept <| (← IO.ofExcept <| spec.getObjVal? "tasks").getArr?
  initSearchPath (← findSysroot)
  unsafe enableInitializersExecution
  let opts := ({} : Options).setBool `autoImplicit false |>.setBool `Elab.async false
  let base ← importModules (modules.map fun m => ({module := m.toName} : Import)) opts
    (trustLevel := 0) (loadExts := true)
  IO.println (Json.mkObj [("stage", toJson "shared_import_ready"),
    ("tasks", toJson items.size)]).compress
  for item in items do
    let output ← IO.ofExcept <| item.getObjValAs? String "output"
    let result ← try runTask base item catch e =>
      pure <| Json.mkObj [("status", toJson "worker_error"), ("error", toJson e.toString)]
    IO.FS.writeFile (output ++ "/native-result.json") result.pretty
    IO.println result.compress
