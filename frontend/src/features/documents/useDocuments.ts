import { useEffect, useState } from "react";

import { listDocuments } from "../../api/client";
import type { DocumentItem } from "../../api/types";
import { useUser } from "../user/useUser";

type DocumentsState = {
    userId: string;
    documents: DocumentItem[];
    isLoading: boolean;
    error: string | null;
};

export function useDocuments() {
    const { userId } = useUser();

    const [state, setState] = useState<DocumentsState>({
        userId,
        documents: [],
        isLoading: true,
        error: null,
    });

    useEffect(() => {
        let ignore = false;

        listDocuments(userId)
            .then((data) => {
                if (!ignore) {
                    setState({
                        userId,
                        documents: data,
                        isLoading: false,
                        error: null,
                    });
                }
            })
            .catch((err) => {
                if (!ignore) {
                    setState({
                        userId,
                        documents: [],
                        isLoading: false,
                        error:
                            err instanceof Error
                                ? err.message
                                : "Something went wrong",
                    });
                }
            });

        return () => {
            ignore = true;
        };
    }, [userId]);

    const isCurrentUser = state.userId === userId;

    return {
        documents: isCurrentUser ? state.documents : [],
        isLoading: !isCurrentUser || state.isLoading,
        error: isCurrentUser ? state.error : null,
    };
}