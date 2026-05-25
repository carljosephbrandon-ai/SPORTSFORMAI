function UserPanel({
  users,
  selectedUserUid,
  setSelectedUserUid,
  showAddUserForm,
  setShowAddUserForm,
  newUserDisplayName,
  setNewUserDisplayName,
  newUserSport,
  setNewUserSport,
  onCreateUser,
  onOpenSettings,
}) {
  return (
    <section className="user-panel">
      <div className="user-panel-controls">
        <label htmlFor="current-user">Current User</label>
        <select
          id="current-user"
          value={selectedUserUid}
          onChange={(event) => setSelectedUserUid(event.target.value)}
        >
          {users.length === 0 ? (
            <option value="">No users yet</option>
          ) : (
            users.map((user) => (
              <option key={user.uid} value={user.uid}>
                {user.display_name} ({user.sport})
              </option>
            ))
          )}
        </select>
        <button
          type="button"
          onClick={() => setShowAddUserForm((previous) => !previous)}
          title="add new user"
          aria-label="add new user"
        >
          +
        </button>
        <button
          type="button"
          className="settings-button"
          onClick={onOpenSettings}
          title="Settings"
          aria-label="Settings"
        >
          ⚙
        </button>
      </div>

      {showAddUserForm ? (
        <form className="add-user-form" onSubmit={onCreateUser}>
          <input
            type="text"
            placeholder="Display name"
            value={newUserDisplayName}
            onChange={(event) => setNewUserDisplayName(event.target.value)}
          />
          <input
            type="text"
            placeholder="Sport"
            value={newUserSport}
            onChange={(event) => setNewUserSport(event.target.value)}
          />
          <button type="submit">Save User</button>
        </form>
      ) : null}
    </section>
  );
}

export default UserPanel;
