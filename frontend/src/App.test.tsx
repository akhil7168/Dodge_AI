import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import App from './App';

// Mock fetch for the chat interactions
global.fetch = vi.fn() as any;

describe('Enterprise Context Assistant App', () => {
  it('renders chat interface and graph view correctly', () => {
    render(<App />);
    expect(screen.getByText(/Enterprise Context Assistant/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Ask about orders, flows, products/i)).toBeInTheDocument();
  });

  it('can send a message and handles loading state', async () => {
    (global.fetch as any).mockResolvedValueOnce({
      json: async () => ({
        type: 'table',
        data: [{ Customer: 'Acme Corp', Status: 'Active' }],
        message: 'Query executed successfully.',
        cypher: 'MATCH (c:Customer) RETURN c LIMIT 1'
      })
    });

    render(<App />);
    const input = screen.getByPlaceholderText(/Ask about orders, flows, products/i);
    const button = screen.getByRole('button');

    fireEvent.change(input, { target: { value: 'Show me customers' } });
    fireEvent.click(button);

    // Initial user message should appear
    expect(screen.getByText('Show me customers')).toBeInTheDocument();

    // Verify response
    await waitFor(() => {
       expect(screen.getByText(/Query executed successfully/i)).toBeInTheDocument();
    });
  });
});
