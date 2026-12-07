import Lake
open Lake DSL

package «gingerbread-bench» where
  leanOptions := #[
    ⟨`autoImplicit, false⟩
  ]

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git" @ "v4.14.0"

@[default_target]
lean_lib «GingerbreadBench» where
  srcDir := "."
