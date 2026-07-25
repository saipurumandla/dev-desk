package main

import (
	"fmt"
	"net/http"
)

// Server serves the ledger over http.
type Server struct {
	addr string
}

// Start listens until the process stops.
func (s *Server) Start() error {
	fmt.Println("listening on", s.addr)
	return http.ListenAndServe(s.addr, nil)
}

func main() {
	s := &Server{addr: ":8080"}
	if err := s.Start(); err != nil {
		panic(err)
	}
}
