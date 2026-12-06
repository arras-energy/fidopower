The FIDOpower application supports Arras Energy by providing an environment in which users can access, run, end modify tools often used with `arras` and its modules.  FIDOpower tools are implemented as [Marimo notebooks](https://marimo.io/) that are run in an `arras` environment and therefore provide users with full access to all the libraries and modules available in `arras`.

## Main page

The main page has a top-bar with controls that are always accessible, a tab-bar with tabs that are accessible contingent on certain modules, data, or files being accessible or loaded in memory, and a page display that is determined by the tab selected. The overall appearance is similar to the `arras` editor.

## Top-bar

The left-most item on the top-bar is branding control. When clicked this raises a popup window with the name, version, copyrights, and disclaimers.

The next item is the working folder dropdown selector to be used for identifying the working folder in which projects are found.

The right-most item is the exit button, which closes the window and shuts down the server after confirmation that it is ok to do so. If there is any unsaved data, the confirmation windows should say so.

## Tab-bar

The tab-bar contains the following items in the order list left to right

### Projects

When selected, this tab shows a list of all projects stored in the working folder as git repositories. Each project is listed with "Hide", "Archive", "Rename", and "Delete" buttons to its right.

Below the list of project is shown a list of all archived projects, each with "Extract", "Rename", and "Delete" buttons to its right.

The project and archive lists show the name, size, and last change date with sort buttons for each.

Above the list of projects are the following buttons:

  - "New" which open a dialog to enter the project name and initializes an empty repository by that name in the working folder.
  - "Show" which returns a hidden project to the list of selectable projects by displaying a list of hidden projects and allowing the user to select which ones are to be made visible again.
  - "Clone" which clones a project from another repository into a repository in the the working folder. The clone can be from a selected folder on the local machine or network or a URL to a valid github or gitlab repository.

  - "Commit" which commits the latest changes to the local repository using a dialog to enter the summary and description.
  - "Revert" which undoes the most recent commit.
  - "Remote" which is a dropdown displaying the following buttons
    - "Attach" which opens a dialog to enter the URL for remote repository
    - "Detach" which confirms removing the remote repository
    - "Pull" which pulls updates from the remote repository
    - "Fetch" which updates the branch list from the repository
    - "Push" which pushes the latest changes to the remote repository
    - "Branch" which creates and/or selects a branch

### Libraries

When selected "Libraries" shows a list of available of Arras library repositories. A folder or URL can be entered in the library selection window which contains the Arras Energy organization `https://github.com/arras-energy` by default. Libraries are identified as repositories that start with `library-`. If no libraries are found, then "No library repositories found." is displayed on the page.

The list is displayed with checkboxes to indicate that the library is a submodule of the selected project. When checked, the "Sync" button is enabled when updates are available and when clicked synchronizes the local submodule folder with the remote repository. 

To the right of the "Sync" button are the "Run" and "Edit" buttons, which open the marimo run and edit commands, respectively, on the submodule folder. To the right of those is the "Delete" button, which deletes the submodule after confirmation.

### Data

When selected "Data" shows a list of available Arras data repositories. A folder or URL can be entered in the data selection window which contains the Arras Energy organization `https://github.com/arras-energy` by default. Data are identified as repositories that start with `data-`. If no data are found, then "No data repositories found." is displayed on the page.

The list is displayed with checkboxes to indicate that the data is a submodule of the selected project. 
When checked, the "Sync" button is enabled when updates are available and when clicked synchronizes the local submodule folder with the remote repository.

To the right of the "Sync" button are the "Run" and "Edit" buttons, which open the marimo run and edit commands, respectively, on the submodule folder. To the right of those is the "Delete" button, which deletes the submodule after confirmation.

### Analytics

When selected "Analytics" shows a list of available Arras analytics repositories. A folder or URL can be entered in the analytics selection window which contains the Arras Energy organization `https://github.com/arras-energy` by default. Analytics are identified as repositories that start with `analytics-`. If no data are found, then "No analysis repositories found." is displayed on the page.

The list is displayed with checkboxes to indicate that the analytics is a submodule of the selected project. When checked, the "Sync" button is enabled when updates are available and when clicked synchronizes the local submodule folder with the remote repository.

To the right of the "Sync" button are the "Run" and "Edit" buttons, which open the marimo run and edit commands, respectively, on the submodule folder. To the right of those is the "Delete" button, which deletes the submodule after confirmation.
