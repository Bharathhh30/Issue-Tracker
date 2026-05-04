// Common API response wrapper types

export interface DataResponse<T> {
  data: T;
  message?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  has_next: boolean;
}
