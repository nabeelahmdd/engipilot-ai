interface LoaderProps {
  message?: string;
}

export default function Loader({ message = "Loading..." }: LoaderProps) {
  return (
    <div className="d-flex flex-column align-items-center py-5" role="status">
      <div className="spinner-border text-primary" aria-hidden="true" />

      <span className="mt-3 text-body-secondary">{message}</span>
    </div>
  );
}
