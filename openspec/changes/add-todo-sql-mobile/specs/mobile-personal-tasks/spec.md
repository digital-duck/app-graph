# Spec Delta

## Purpose

Lets a signed-in user see, add, finish and delete their own personal tasks (tasks that belong to no project) from the
phone, with the same rules the server applies on the web.

## ADDED Requirements

### Requirement: List personal tasks
The app SHALL show the signed-in user's personal tasks, and only those, ordered with unfinished tasks before done ones.

#### Scenario: Tasks exist
- **WHEN** the tasks screen opens
- **THEN** each personal task is listed with its title, status and due date, if it has one

#### Scenario: Project tasks hidden
- **GIVEN** the user also belongs to projects with tasks assigned to them
- **WHEN** the tasks screen opens
- **THEN** those project tasks are not listed

#### Scenario: No tasks
- **WHEN** the user has no personal tasks
- **THEN** the screen says so and offers the add control

#### Scenario: Refresh
- **WHEN** the user pulls the list down
- **THEN** the list is loaded again from the server

### Requirement: Add a personal task
The app SHALL let the user add a personal task by title.

#### Scenario: Add
- **WHEN** the user enters a title and confirms
- **THEN** the task is created on the server and appears in the list as not done

#### Scenario: Blank title
- **WHEN** the title is empty or only spaces
- **THEN** no request is sent

#### Scenario: Server rejects the task
- **WHEN** the server returns an error, such as a title over 200 characters
- **THEN** the message is shown and the typed title is kept

### Requirement: Finish and reopen a task
The app SHALL let the user mark a personal task done and mark it not done again.

#### Scenario: Mark done
- **WHEN** the user checks an unfinished task
- **THEN** the server records it as done and the list shows it as done

#### Scenario: Reopen
- **WHEN** the user unchecks a done task
- **THEN** the server records it as not done and the list shows it as not done

### Requirement: Delete a task
The app SHALL let the user delete a personal task after confirming.

#### Scenario: Confirmed delete
- **WHEN** the user deletes a task and confirms
- **THEN** the task is removed on the server and from the list

#### Scenario: Cancelled delete
- **WHEN** the user cancels the confirmation
- **THEN** nothing changes

### Requirement: Failed actions leave the list true
The app SHALL show the list as the server has it after any failed action and SHALL tell the user what failed.

#### Scenario: Network failure on a change
- **WHEN** marking a task done fails because the server is unreachable
- **THEN** the task still shows as not done and an error names the action and the address tried

#### Scenario: Task gone
- **GIVEN** the task was deleted elsewhere
- **WHEN** the user acts on it and the server answers 404
- **THEN** the task is removed from the list
