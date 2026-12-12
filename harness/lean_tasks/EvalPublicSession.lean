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

structure PublicTask where
  prior : Environment
  foundationNames : Array Name
  config : Json

def preparePublicTask (base : Environment) (config : Json) : IO PublicTask := do
  let file ← IO.ofExcept <| config.getObjValAs? String "foundation_body"
  let (foundation, messages) ← processBody base `Foundation file
  if messages.hasErrors then throw <| IO.userError (← commandMessages messages)
  let names := (foundation.constants.toList.filterMap fun (n, _) =>
    if (base.find? n).isNone then some n else none).toArray
  let file ← IO.ofExcept <| config.getObjValAs? String "specification_body"
  let (prior, messages) ← processBody foundation `Expected file
  if messages.hasErrors then throw <| IO.userError (← commandMessages messages)
  return ⟨prior, names, config⟩

def emitPublic (j : Json) : IO Unit := do
  let output ← IO.getStdout
  output.putStrLn ("@@CORE20@@" ++ j.compress)
  output.flush

def main (_args : List String) : IO Unit := do
  initSearchPath (← findSysroot)
  unsafe enableInitializersExecution
  let opts := ({} : Options).setBool `autoImplicit false |>.setBool `Elab.async false
  let base ← importModules #[{module := `Mathlib}, {module := `Batteries.Tactic.Alias}] opts
    (trustLevel := 0) (loadExts := true)
  emitPublic <| Json.mkObj [("event", toJson "ready"), ("mathlib_imports", toJson (1 : Nat))]
  let input ← IO.getStdin
  let mut tasks : Std.HashMap String PublicTask := {}
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let result ← try
      let request ← IO.ofExcept <| Json.parse line
      if (request.getObjValAs? Bool "quit").toOption == some true then break
      let id ← IO.ofExcept <| request.getObjValAs? String "task"
      let task ← match tasks[id]? with
        | some task => pure task
        | none => do
          let config ← IO.ofExcept <| request.getObjVal? "config"
          let task ← preparePublicTask base config
          tasks := tasks.insert id task
          pure task
      let body ← IO.ofExcept <| request.getObjValAs? String "body"
      let output ← IO.ofExcept <| request.getObjValAs? String "output"
      let (env, messages) ← processBody task.prior `Submission body
      let diagnostics ← commandMessages messages
      IO.FS.writeFile (output ++ "/diagnostics.txt") diagnostics
      let mut valid := false
      let mut typeMatches := false
      if !messages.hasErrors then
        let audit ← auditTask env task.foundationNames task.prior task.config
        IO.FS.writeFile (output ++ "/audit.json") audit.pretty
        valid := (audit.getObjValAs? Bool "valid").toOption == some true
        if let .ok target := audit.getObjVal? "target" then
          typeMatches := (target.getObjValAs? Bool "type_matches_original").toOption == some true
      pure <| Json.mkObj [("event", toJson "check"), ("task", toJson id),
        ("compiled", toJson (!messages.hasErrors)), ("accepted", toJson valid),
        ("statement_matches", toJson typeMatches), ("diagnostics", toJson diagnostics)]
    catch e => pure <| Json.mkObj [("event", toJson "error"), ("message", toJson e.toString)]
    emitPublic result
