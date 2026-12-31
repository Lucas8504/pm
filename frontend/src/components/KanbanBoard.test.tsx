import { render, screen, waitFor, within, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanBoard } from "@/components/KanbanBoard";
import * as api from "@/lib/api";

vi.mock("@/lib/api");

const mockedApi = api as any;

describe("KanbanBoard (integration with API)", () => {
  const mockBoard = {
    columns: [
      { id: "col-1", title: "Backlog", cardIds: ["card-1", "card-2"] },
      { id: "col-2", title: "In Progress", cardIds: ["card-3"] },
      { id: "col-3", title: "Done", cardIds: [] },
    ],
    cards: {
      "card-1": { id: "card-1", title: "Card 1", details: "Details 1" },
      "card-2": { id: "card-2", title: "Card 2", details: "Details 2" },
      "card-3": { id: "card-3", title: "Card 3", details: "Details 3" },
    },
  };

  const mockCard = { id: "card-new", title: "New Card", details: "New details" };

  beforeEach(() => {
    mockedApi.checkSession.mockResolvedValue(true);
    mockedApi.fetchBoard.mockResolvedValue(mockBoard);
    mockedApi.createCard.mockImplementation(async (_colId: string, title: string, details: string) => ({
      id: "card-new",
      title,
      details,
    }));
    mockedApi.deleteCard.mockResolvedValue(undefined);
    mockedApi.moveCard.mockResolvedValue(mockBoard);
    mockedApi.renameColumn.mockResolvedValue(undefined);
  });

  const getColumnByTitle = (title: string) =>
    screen.getAllByTestId(/column-/i).find((col) =>
      within(col).getByLabelText("Column title").value === title
    );

  it("renders columns from API data", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByTestId(/column-/i)).toHaveLength(3);
    });
    expect(mockedApi.fetchBoard).toHaveBeenCalledTimes(1);
  });

  it("adds and removes a card via API", async () => {
    render(<KanbanBoard />);
    await waitFor(() => {
      expect(screen.getAllByTestId(/column-/i)).toHaveLength(3);
    });

    const column = getColumnByTitle("Backlog");
    if (!column) throw new Error("Column not found");

    const addButton = within(column).getByRole("button", { name: /add a card/i });
    await act(async () => {
      await userEvent.click(addButton);
    });

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    const detailsInput = within(column).getByPlaceholderText(/details/i);

    await act(async () => {
      await userEvent.type(titleInput, "Nueva tarjeta");
      await userEvent.type(detailsInput, "Detalles de prueba");
      await userEvent.click(within(column).getByRole("button", { name: /add card/i }));
    });

    await waitFor(() => {
      expect(mockedApi.createCard).toHaveBeenCalledWith(
        "col-1",
        "Nueva tarjeta",
        "Detalles de prueba"
      );
    });

    await waitFor(() => {
      expect(screen.getByText("Nueva tarjeta")).toBeInTheDocument();
    });

    // Remove the card
    const deleteButton = within(column).getByRole("button", {
      name: /delete nueva tarjeta/i,
    });
    await act(async () => {
      await userEvent.click(deleteButton);
    });

    await waitFor(() => {
      expect(mockedApi.deleteCard).toHaveBeenCalledWith("card-new");
    });
  });

  it("shows loading state initially", async () => {
    mockedApi.fetchBoard.mockImplementation(
      () => new Promise((resolve) => setTimeout(() => resolve(mockBoard), 100))
    );
    render(<KanbanBoard />);
    expect(screen.getByText("Cargando tablero...")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.queryByText("Cargando tablero...")).not.toBeInTheDocument();
    });
    mockedApi.fetchBoard.mockResolvedValue(mockBoard);
  });
});