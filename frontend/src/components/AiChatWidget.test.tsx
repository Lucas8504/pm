import { render, screen, waitFor, within, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AiChatWidget } from "@/components/AiChatWidget";
import * as api from "@/lib/api";

vi.mock("@/lib/api");

const mockedApi = api as any;

describe("AiChatWidget", () => {
  const mockBoard = {
    columns: [
      { id: "col-1", title: "Backlog", cardIds: [] },
    ],
    cards: {},
  };

  const mockResponse = {
    reply: "Respuesta de IA",
    applied: {
      created: 1,
      updated: 0,
      moved: 0,
      deleted: 0,
      renamed: 0,
      skipped: 0,
    },
    board: {
      columns: [
        { id: "col-1", title: "Backlog", cardIds: ["card-new"] },
      ],
      cards: {
        "card-new": { id: "card-new", title: "Nueva tarjeta", details: "detalle" },
      },
    },
  };

  beforeEach(() => {
    mockedApi.aiChat.mockResolvedValue(mockResponse);
  });

  const setBoardMock = vi.fn();

  it("renders closed chat button initially", () => {
    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    expect(screen.getByLabelText("Abrir chat con IA")).toBeInTheDocument();
  });

  it("opens chat panel when button clicked", async () => {
    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    expect(screen.getByText("Asistente IA")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Escribe tu mensaje...")).toBeInTheDocument();
  });

  it("sends message and displays AI response", async () => {
    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    const input = screen.getByPlaceholderText("Escribe tu mensaje...");
    await act(async () => {
      await userEvent.type(input, "Hola IA");
      await userEvent.keyboard("{Enter}");
    });

    await waitFor(() => {
      expect(screen.getByText("Hola IA")).toBeInTheDocument();
    });

    await waitFor(() => {
      expect(screen.getByText("Respuesta de IA")).toBeInTheDocument();
    });

    expect(mockedApi.aiChat).toHaveBeenCalledTimes(1);
  });

  it("calls onBoardUpdate when AI returns board updates", async () => {
    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    const input = screen.getByPlaceholderText("Escribe tu mensaje...");
    await act(async () => {
      await userEvent.type(input, "Crea una tarjeta");
      await userEvent.keyboard("{Enter}");
    });

    await waitFor(() => {
      expect(setBoardMock).toHaveBeenCalled();
    });

    const calledBoard = setBoardMock.mock.calls[0][0];
    expect(calledBoard).toEqual(mockResponse.board);
  });

  it("shows loading state while waiting for response", async () => {
    let resolvePromise: (value: any) => void;
    const promise = new Promise((resolve) => {
      resolvePromise = resolve;
    });
    mockedApi.aiChat.mockReturnValue(promise);

    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    const input = screen.getByPlaceholderText("Escribe tu mensaje...");
    await act(async () => {
      await userEvent.type(input, "Test");
      await userEvent.keyboard("{Enter}");
    });

    expect(screen.getByText("Pensando...")).toBeInTheDocument();

    resolvePromise({
      reply: "OK",
      applied: { created: 0, updated: 0, moved: 0, deleted: 0, renamed: 0, skipped: 0 },
      board: { columns: [], cards: {} },
    });

    await waitFor(() => {
      expect(screen.queryByText("Pensando...")).not.toBeInTheDocument();
    });
  });

  it("closes chat when close button clicked", async () => {
    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    // Click the close button in the header using test ID
    await act(async () => {
      await userEvent.click(screen.getByTestId("chat-close-button"));
    });

    expect(screen.getByLabelText("Abrir chat con IA")).toBeInTheDocument();
  });

  it("disables input and button while loading", async () => {
    let resolvePromise: (value: any) => void;
    const promise = new Promise((resolve) => {
      resolvePromise = resolve;
    });
    mockedApi.aiChat.mockReturnValue(promise);

    render(<AiChatWidget onBoardUpdate={setBoardMock} />);
    
    await act(async () => {
      await userEvent.click(screen.getByLabelText("Abrir chat con IA"));
    });

    const input = screen.getByPlaceholderText("Escribe tu mensaje...");
    const button = screen.getByRole("button", { name: /enviar/i });

    await act(async () => {
      await userEvent.type(input, "Test");
      await userEvent.keyboard("{Enter}");
    });

    expect(input).toBeDisabled();
    expect(button).toBeDisabled();

    resolvePromise({
      reply: "OK",
      applied: { created: 0, updated: 0, moved: 0, deleted: 0, renamed: 0, skipped: 0 },
      board: { columns: [], cards: {} },
    });
  });
});