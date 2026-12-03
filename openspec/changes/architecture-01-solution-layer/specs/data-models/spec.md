## MODIFIED Requirements

### Requirement: ProjectBundle Extension

The system SHALL extend `ProjectBundle` with optional change tracking and helper methods.
Approved architecture context SHALL use the existing optional schema extension mechanism.

#### Scenario: Add Change Tracking to ProjectBundle

- **GIVEN** a project bundle needs change tracking support
- **WHEN** schema version is v1.1
- **THEN** `ProjectBundle` includes:
  - Optional `change_tracking: ChangeTracking | None` field
  - `get_active_changes()` helper method (returns list of non-archived proposals)
  - `get_feature_deltas(change_name: str)` helper method (returns deltas for specific change)

#### Scenario: Query Active Changes

- **GIVEN** a project bundle with change tracking
- **WHEN** `get_active_changes()` is called
- **THEN** returns list of `ChangeProposal` objects with status "proposed" or "in-progress"
- **AND** excludes archived changes

#### Scenario: Query Feature Deltas

- **GIVEN** a project bundle with or without change tracking
- **WHEN** `get_feature_deltas(change_name)` is called with a non-empty change name
- **THEN** it returns the `FeatureDelta` objects for the specified change
- **AND** it returns an empty list if no change matches or `change_tracking` is `None`
- **WHEN** `get_feature_deltas("")` is called
- **THEN** the call is rejected before change tracking is consulted

#### Scenario: Helper Method - get_active_changes() Detailed Behavior

- **GIVEN** a project bundle with change tracking containing multiple proposals
- **WHEN** `get_active_changes()` is called
- **THEN** returns list of `ChangeProposal` objects
- **AND** includes only proposals with status "proposed" or "in-progress"
- **AND** excludes proposals with status "applied" or "archived"
- **AND** returns empty list if no active changes exist
- **AND** returns empty list if `change_tracking` is None
- **AND** preserves original order of proposals

#### Scenario: Helper Method - get_feature_deltas() Detailed Behavior

- **GIVEN** a project bundle that may contain change tracking and feature deltas
- **WHEN** `get_feature_deltas(change_name)` is called with a non-empty name that matches an existing change
- **THEN** it returns the `FeatureDelta` objects for that change
- **AND** it preserves the order of those deltas
- **WHEN** `get_feature_deltas(change_name)` is called with an unknown non-empty name
- **THEN** it returns an empty list
- **WHEN** `get_feature_deltas(change_name)` is called with a non-empty name and `change_tracking` is `None`
- **THEN** it returns an empty list
- **WHEN** `get_feature_deltas("")` is called
- **THEN** the call is rejected before change tracking is consulted

#### Scenario: Preserve bundles without architecture context

- **GIVEN** an existing bundle without architecture context
- **WHEN** the bundle is loaded and serialized again
- **THEN** it remains valid without migration and the architecture namespace remains absent
- **AND** existing bundle values and supported behavior are preserved.

#### Scenario: Preserve imported architecture context

- **GIVEN** approved architecture context and its exact source identity
- **WHEN** it is stored and reloaded through the bundle extensions
- **THEN** the optional namespace preserves the records, exact source identity and explicitly supplied associations
- **AND** requirement associations are optional.
