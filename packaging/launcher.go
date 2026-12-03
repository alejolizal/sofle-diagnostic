// Lanzador de consola. La lógica de diagnóstico está en la aplicación Python.
package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"crypto/sha256"
	_ "embed"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
)

//go:embed payload.zip
var payload []byte

func interpreter() string {
	if runtime.GOOS == "windows" {
		return "python.exe"
	}
	return "bin/python3"
}

func runtimePath() (string, error) {
	base, err := os.UserCacheDir()
	if err != nil {
		return "", err
	}
	digest := sha256.Sum256(payload)
	base = filepath.Join(base, "SofleDiagnostics")
	root := filepath.Join(base, fmt.Sprintf("%x", digest[:12]))
	if _, err := os.Stat(filepath.Join(root, interpreter())); err == nil {
		return root, nil
	}
	if err := os.MkdirAll(base, 0700); err != nil {
		return "", err
	}
	stage, err := os.MkdirTemp(base, ".runtime-")
	if err != nil {
		return "", err
	}
	defer os.RemoveAll(stage)

	files, err := zip.NewReader(bytes.NewReader(payload), int64(len(payload)))
	if err != nil {
		return "", err
	}
	for _, file := range files.File {
		if !filepath.IsLocal(filepath.FromSlash(file.Name)) {
			return "", fmt.Errorf("nombre de recurso inválido: %s", file.Name)
		}
		if err := extract(file, filepath.Join(stage, file.Name)); err != nil {
			return "", err
		}
	}
	if err := os.Rename(stage, root); err != nil {
		// Otro proceso puede haber publicado el mismo contenido completo.
		if _, check := os.Stat(filepath.Join(root, interpreter())); check != nil {
			return "", err
		}
	}
	return root, nil
}

func extract(file *zip.File, path string) error {
	src, err := file.Open()
	if err != nil {
		return err
	}
	defer src.Close()
	if err := os.MkdirAll(filepath.Dir(path), 0700); err != nil {
		return err
	}
	mode := os.FileMode(0600)
	if file.Name == interpreter() {
		mode = 0700
	}
	dst, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, mode)
	if err != nil {
		return err
	}
	_, err = io.Copy(dst, src)
	return errors.Join(err, dst.Close())
}

func run() (int, error) {
	root, err := runtimePath()
	if err != nil {
		return 1, err
	}
	args := append([]string{"-I", "-X", "utf8", filepath.Join(root, "start.py")}, os.Args[1:]...)
	child := exec.Command(filepath.Join(root, interpreter()), args...)
	child.Stdin, child.Stdout, child.Stderr = os.Stdin, os.Stdout, os.Stderr
	err = child.Run()
	var failure *exec.ExitError
	if errors.As(err, &failure) {
		return failure.ExitCode(), nil
	}
	if err != nil {
		return 1, err
	}
	return 0, nil
}

func main() {
	code, err := run()
	if err != nil {
		fmt.Fprintln(os.Stderr, "No se pudo iniciar Sofle Diagnostics.", err)
	}
	if runtime.GOOS == "windows" && len(os.Args) == 1 {
		fmt.Fprint(os.Stderr, "\nPulsa Enter para cerrar. ")
		bufio.NewReader(os.Stdin).ReadString('\n')
	}
	os.Exit(code)
}
